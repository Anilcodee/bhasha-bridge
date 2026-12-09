"""Protocol/lifecycle tests without importing NeMo, acquiring checkpoints or using speech."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import Mock

from bhasha_bridge.asr_client import AsrWorkerClient, WorkerInferenceError, WorkerLanguageError, WorkerUnavailable
from bhasha_bridge.asr_worker import SwappableAsrManager, dispatch
from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.contracts import Language
from bhasha_bridge.providers.indicconformer import AsrLoadingError, AsrResult
from bhasha_bridge.launch_speech import stop_child


class WorkerProtocolTests(unittest.TestCase):
    def test_health_is_lazy_and_errors_are_sanitized(self):
        model=Mock();model.loaded=False
        status,health=dispatch(model,'/health',b'','instance')
        self.assertEqual(status,200);self.assertFalse(health['loaded'])
        model.transcribe_measured.assert_not_called()
        for exception,expected in ((AudioValidationError('SECRET'),400),(AsrLoadingError('SECRET'),503),(RuntimeError('SECRET'),502)):
            model.transcribe_measured.side_effect=exception
            status,response=dispatch(model,'/transcribe',b'explicit-test-double','i')
            self.assertEqual(status,expected);self.assertNotIn('SECRET',str(response))

    def test_unicode_result_times_and_unknown_route(self):
        model=Mock();model.transcribe_measured.return_value=AsrResult('EXPLICIT TEST DOUBLE ಕನ್ನಡ',1,2,3,.2)
        status,response=dispatch(model,'/transcribe',b'double','i')
        self.assertEqual(response['transcript'],'EXPLICIT TEST DOUBLE ಕನ್ನಡ')
        self.assertEqual(response['timing']['preprocessing_seconds'],.2)
        self.assertEqual(dispatch(model,'/unknown',b'','i')[0],404)
        self.assertEqual(dispatch(model,'/transcribe',b'','i')[0],400)

    def connection(self,status,body):
        factory=Mock();connection=factory.return_value
        connection.getresponse.return_value.status=status
        connection.getresponse.return_value.read.return_value=body
        return factory,connection

    def test_client_response_validation_and_cleanup(self):
        for status,body,error in ((200,b'not json',WorkerUnavailable),(200,b'[]',WorkerUnavailable),
                (200,b'{}',WorkerInferenceError),(400,b'{}',AudioValidationError),(503,b'{}',WorkerUnavailable),(502,b'{}',WorkerInferenceError),
                (200,b'x'*65537,WorkerUnavailable)):
            factory,connection=self.connection(status,body)
            with self.subTest(status=status),self.assertRaises(error):AsrWorkerClient('/explicit-test',connection_factory=factory).recognize(b'test')
            connection.close.assert_called_once()
        factory,connection=self.connection(200,json.dumps({'transcript':'EXPLICIT TEST DOUBLE ಕನ್ನಡ','timing':{}}).encode())
        self.assertIn('ಕನ್ನಡ',AsrWorkerClient('/test',connection_factory=factory).recognize(b'double')['transcript'])
        connection.close.assert_called_once()

    def test_timeout_and_owned_child_shutdown(self):
        factory=Mock();factory.return_value.request.side_effect=TimeoutError('TEST')
        with self.assertRaises(WorkerUnavailable):AsrWorkerClient('/test',connection_factory=factory).health()
        factory.return_value.close.assert_called_once()
        child=Mock();child.poll.return_value=None;child.wait.side_effect=[subprocess.TimeoutExpired('test',1),0]
        stop_child(child,grace=.01);child.terminate.assert_called_once();child.kill.assert_called_once()
        stop_child(None)

    def test_swappable_manager_and_bidirectional_client(self):
        created=[]
        def make_rec(language,checkpoint):
            rec=Mock();rec.language=language;rec.loaded=True
            rec.transcribe_measured.return_value=AsrResult(f'EXPLICIT {language.value} DOUBLE',.1,.2,1.0)
            created.append((language,checkpoint,rec))
            return rec
        with TemporaryDirectory() as directory:
            kn,hi=Path(directory)/'kn.nemo',Path(directory)/'hi.nemo'
            kn.touch();hi.touch()
            manager=SwappableAsrManager({Language.KANNADA:kn,Language.HINDI:hi},_factory=make_rec)
            status,health=dispatch(manager,'/health',b'','inst')
            self.assertEqual(status,200);self.assertEqual(health['languages'],['hi','kn']);self.assertFalse(health['loaded'])
            status,res=dispatch(manager,'/transcribe?lang=hi',b'wav','inst')
            self.assertEqual(status,200);self.assertEqual(res['language'],'hi')
            self.assertEqual(manager.active_language,'hi')
            status,res=dispatch(manager,'/transcribe?lang=kn',b'wav','inst')
            self.assertEqual(status,200);self.assertEqual(res['language'],'kn')
            self.assertEqual(manager.active_language,'kn')
            self.assertEqual(len(created),2)
            self.assertEqual(dispatch(manager,'/transcribe?lang=en',b'wav','inst')[0],400)
            single=SwappableAsrManager({Language.KANNADA:kn},_factory=make_rec)
            self.assertEqual(dispatch(single,'/transcribe?lang=hi',b'wav','inst'), (400,{'error':'language_not_configured'}))
        factory,conn=self.connection(200,json.dumps({'transcript':'EXPLICIT TEST हिन्दी','language':'hi','timing':{}}).encode())
        out=AsrWorkerClient('/test',connection_factory=factory).recognize(b'wav','hi')
        self.assertEqual(out['language'],'hi')
        self.assertEqual(conn.request.call_args.args[1],'/transcribe?lang=hi')
        factory,conn=self.connection(400,json.dumps({'error':'language_not_configured'}).encode())
        with self.assertRaises(WorkerLanguageError):AsrWorkerClient('/test',connection_factory=factory).recognize(b'wav','hi')
        with self.assertRaises(WorkerLanguageError):AsrWorkerClient('/test',connection_factory=factory).recognize(b'wav','en')


@unittest.skipUnless(sys.platform=='linux','Owner-private Unix worker lifecycle is tested in WSL')
class UnixLifecycleTests(unittest.TestCase):
    def test_real_socket_lazy_start_duplicate_refusal_shutdown_and_cleanup(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'asr.sock';checkpoint=Path(directory)/'explicit-test.nemo';checkpoint.touch()
            command=[sys.executable,'-m','bhasha_bridge.asr_worker','--socket',str(path),'--checkpoint',str(checkpoint)]
            child=subprocess.Popen(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            client=AsrWorkerClient(path)
            try:
                for _ in range(100):
                    try:health=client.health();break
                    except WorkerUnavailable:time.sleep(.03)
                else:self.fail('Test worker did not start')
                self.assertFalse(health['loaded']);self.assertEqual(path.stat().st_mode&0o777,0o600)
                duplicate=subprocess.run(command,capture_output=True,timeout=10)
                self.assertNotEqual(duplicate.returncode,0)
                self.assertEqual(client.health()['instance'],health['instance'])
                self.assertTrue(client.shutdown()['stopping']);child.wait(timeout=5)
                self.assertFalse(path.exists())
            finally:stop_child(child)

    def test_non_socket_is_never_replaced(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'not-a-socket';path.write_text('preserve')
            from bhasha_bridge.asr_worker import run_worker
            with self.assertRaises(RuntimeError):run_worker(path,Path(directory)/'missing.nemo')
            self.assertEqual(path.read_text(),'preserve')

"""Protocol/lifecycle tests without importing NeMo, acquiring checkpoints or using speech."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import Mock

from bhasha_bridge.asr_client import AsrWorkerClient,WorkerUnavailable,WorkerInferenceError
from bhasha_bridge.asr_worker import dispatch
from bhasha_bridge.audio import AudioValidationError
from bhasha_bridge.providers.indicconformer import AsrLoadingError,AsrResult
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

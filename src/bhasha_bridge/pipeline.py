"""Two modes sharing one pretrained provider; no silent glossary failure fallback."""

from dataclasses import asdict
from time import perf_counter
from bhasha_bridge.glossary import Glossary, GlossaryError
from bhasha_bridge.safeguards import CHECKER_VERSION, check_consistency


class TranslationPipeline:
    def __init__(self, provider, glossary_path=None):
        self.provider=provider
        self.glossary_path=glossary_path
        self._glossary=None

    @property
    def glossary(self):
        if self._glossary is None:
            self._glossary=Glossary.load(self.glossary_path)
        return self._glossary

    def run(self,text,direction,mode='baseline'):
        if mode not in ('baseline','glossary'):
            raise GlossaryError('Unknown translation mode')
        start=perf_counter()
        prepared=text; changes=[]
        if mode=='glossary':
            prepared,_,changes=self.glossary.assist(text,direction.source.value)
        measured=getattr(self.provider,'translate_measured',None)
        if callable(measured):
            result=measured(prepared,direction)
            output,load,inference=result.text,result.load_seconds,result.inference_seconds
        else:
            t=perf_counter();output=self.provider.translate(prepared,direction)
            load,inference=0.,perf_counter()-t
        if not isinstance(output,str) or not output.strip():
            from bhasha_bridge.contracts import TranslationInferenceError
            raise TranslationInferenceError('Empty model output')
        # Baseline model input/output is untouched; the same checks apply to both modes.
        try:
            warnings=check_consistency(text,output,direction,self.glossary)
            matches=[asdict(m) for m in self.glossary.match(text,direction.source.value)]
            version=self.glossary.version
        except GlossaryError:
            if mode=='glossary': raise
            warnings=[dict(code='safeguards_unavailable',message='Glossary checks unavailable.',source_spans=[],target_spans=[],requires_human_review=True)]
            matches=[];version=None
        return dict(translation=output,mode=mode,glossary_version=version,checker_version=CHECKER_VERSION,matched_terms=matches,
                    assistance_changes=changes,warnings=warnings,requires_human_review=True,
                    review_status='unreviewed',safety_notice='Heuristic checks only. No warnings does not establish clinical safety.',
                    timing=dict(load_seconds=load,inference_seconds=inference,pipeline_seconds=perf_counter()-start))

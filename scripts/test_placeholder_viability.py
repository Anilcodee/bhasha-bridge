"""Real-model diagnostic only; placeholders are not enabled in the public modes."""
import argparse
import json
from pathlib import Path
from bhasha_bridge.contracts import Direction, Language
from bhasha_bridge.glossary import Glossary, GlossaryError, protect_exact, restore_exact
from bhasha_bridge.providers.indictrans2 import IndicTrans2Config, IndicTrans2Translator

p=argparse.ArgumentParser();p.add_argument('--model-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
provider=IndicTrans2Translator(IndicTrans2Config(model_dir=a.model_dir,trust_model_code=True))
g=Glossary.load();rows=[]
for source,target,text in [('hi','kn','मुझे ORS चाहिए।'),('kn','hi','ನನಗೆ CBC ಪರೀಕ್ಷೆ ಬೇಕು.')]:
    protected,mapping=protect_exact(text,g.match(text,source))
    result=provider.translate_measured(protected,Direction(Language(source),Language(target)))
    row=dict(source=source,target=target,input=text,protected_input=protected,raw_output=result.text)
    try:row.update(restored_output=restore_exact(result.text,mapping),restoration='passed')
    except GlossaryError as exc:row.update(restoration='rejected',error=str(exc))
    rows.append(row)
a.output.write_text(json.dumps({'public_placeholder_mode_enabled':False,'results':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(rows,ensure_ascii=False),flush=True)

import base64, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from app.analysis.audio import load_audio
from app.analysis.clap import ClapAudioModel, ClapTextModel
from app.search.known_words import VECTORS, describe, _vectors, read_words
from app.settings import data_dir, model_dir
from tools.labeled_sounds import fetch_sounds, read_list
from tools.describe_words import main
main()
PHRASES = """dusty vinyl snare;warm analog pad;punchy kick drum;dark cinematic drone;bright pluck;metallic impact;soft piano chord;deep sub bass;crispy hi hat;distorted 808 bass;female singing;aggressive growl bass;airy flute;lofi drum loop;creepy horror atmosphere;glitchy percussion;wooden knock;short clap with reverb;energetic techno loop;acoustic guitar strumming;angry shouting voice;whispering voice;happy ukulele melody;funky slap bass;big orchestral hit;watery texture;noisy riser;tight dry snare;gritty synth lead;relaxed jazz drum loop;glass breaking;robot voice;ethereal choir;fast shaker loop;heavy metal guitar riff;tribal drum loop;rain on a window;sad violin;retro video game sound;whoosh""".split(";")
sounds=read_list(); folder=data_dir()/"labeled-sounds"; fetch_sounds(sounds,folder)
audio=ClapAudioModel(model_dir()); text=ClapTextModel(model_dir())
with ThreadPoolExecutor(4) as p: A=np.stack(list(p.map(lambda s: audio.embed_audio(load_audio(s.path_in(folder))),sounds)))
W=np.stack(list(_vectors().values())); mean=W.mean(0)
def norm(x): return x/np.linalg.norm(x)
P=text.embed_texts(PHRASES)
X=text.embed_texts([f"a {w} sound" for w in read_words()]); K=dict(zip(read_words(),X))
def alt(ph):
    import app.search.known_words as m; old=m._vectors; m._vectors=lambda: K
    try: return m.describe(ph)
    finally: m._vectors=old
def top(v,n): return set(np.argsort(-(A@v))[:n])
rows=[]
for ph,t in zip(PHRASES,P):
    try: a=describe(ph); b=alt(ph)
    except Exception as e: rows.append(f"{ph}: unknown {e}"); continue
    r=[ph]
    for v in (a,b): r.append(f"cos {t@v:.2f} top10in30 {len(top(v,10)&top(t,30))} top20 {len(top(v,20)&top(t,20))} corr {np.corrcoef(A@t,A@v)[0,1]:.2f}")
    r.append("FULL "+", ".join(sounds[i].title[:28] for i in np.argsort(-(A@t))[:5])); r.append("WORDS "+", ".join(sounds[i].title[:28] for i in np.argsort(-(A@a))[:5]))
    rows.append(" | ".join(r))
for i in range(0,len(rows),10): print("::notice title=words%d::"%i+"%0A".join(x.replace("%","%25") for x in rows[i:i+10]))

import textwrap
print("VECTORS BEGIN"); print("\n".join(textwrap.wrap(base64.b64encode(VECTORS.read_bytes()).decode(), 4000))); print("VECTORS END")

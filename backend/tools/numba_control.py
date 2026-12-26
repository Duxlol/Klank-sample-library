import sys, faulthandler; faulthandler.enable()
if sys.argv[1]=='with': import python_stretch
import numpy as np, librosa
x=np.random.default_rng(1).uniform(-1,1,88200).astype('f4'); librosa.feature.chroma_cqt(y=x,sr=44100); print('fine')

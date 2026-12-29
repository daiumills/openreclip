import tempfile, unittest, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import duration, scan, export, stamp
class EngineTest(unittest.TestCase):
    def test_timestamp(self):
        self.assertEqual(stamp(65.123),"00:01:05,123")
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"source.mp4"; out=Path(tmp)/"clip.mp4"
            # Silence; synthetic test video; no musical content.
            subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=size=320x180:rate=12","-f","lavfi","-i","anullsrc=r=16000:cl=mono","-t","6","-c:v","libx264","-c:a","aac",str(p)],check=True)
            self.assertAlmostEqual(duration(p),6,delta=.2)
            clips=scan(p,5,2); self.assertEqual(clips[0]["start"],0)
            export(p,out,0,1.5)
            self.assertAlmostEqual(duration(out),1.5,delta=.2)
            dims=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",str(out)],text=True).strip()
            self.assertEqual(dims,"1080,1920")
if __name__=="__main__": unittest.main()

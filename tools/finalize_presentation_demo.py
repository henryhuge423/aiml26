"""Set PowerPoint movie playback and export the animated deck's static PDF."""
from pathlib import Path
import json
import win32com.client

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "archive/presentation_versions/2026-12-06/Group11_eye_finalpresentation_original_style_demo"
OUT = ROOT / "archive/presentation_versions/2026-12-06/demo"


def main():
    powerpoint = win32com.client.Dispatch("PowerPoint.Application")
    deck = powerpoint.Presentations.Open(str(BASE.with_suffix(".pptx")), 0, 0, 0)
    try:
        slide = deck.Slides.Item(4)
        movie = next(shape for shape in slide.Shapes if shape.Type == 16)
        animation = movie.AnimationSettings
        animation.Animate = -1
        animation.AdvanceMode = 2
        animation.AdvanceTime = 0
        animation.AnimationOrder = 1
        playback = animation.PlaySettings
        playback.PlayOnEntry = -1
        playback.LoopUntilStopped = 0
        playback.HideWhileNotPlaying = 0
        playback.RewindMovie = 0
        playback.StopAfterSlides = 1
        assert playback.PlayOnEntry == -1
        assert playback.LoopUntilStopped == 0
        assert playback.RewindMovie == 0
        deck.Save()
        deck.SaveAs(str(BASE.with_suffix(".pdf")), 32)
        slide.Export(str(OUT / "slide-04-preview.png"), "PNG", 1600, 900)
        verification = dict(slides=deck.Slides.Count, movie_slide=4, play_on_entry=True,
                            loop=False, rewind=False, static_pdf_poster="final comparison")
        (OUT / "powerpoint-verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(verification))
    finally:
        deck.Close()


if __name__ == "__main__":
    main()

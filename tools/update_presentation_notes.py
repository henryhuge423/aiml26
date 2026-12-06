"""Build the 9-slide static fallback deck on top of merged remote 000abe4.

- Preserves ALL teammates' slides (Slides 2, 5, 6, 7, 8, 9) and ALL teammates' speaker
  notes (Slides 1, 2, 5, 6, 7, 8) verbatim, including the unified white background.
- Updates Slide 1 cover visual (keeping Zihan's Slide 1 speaker notes untouched) to
  introduce the prototype name "GlauCoDoc" with a small subtitle noting its lineage
  under the Eye Sentinel initiative.
- Updates Xinhao's slides (Slides 3 & 4) text and speaker notes to adopt "GlauCoDoc"
  and restore Xinhao's concise ~30 s Slide 3 script plus Q&A details.
- Produces the 9-slide static fallback deck (Group11_eye_finalpresentation_original_style.pptx
  + .pdf) so tools/build_workbench_animation.py --embed-only can embed the paced 35-second
  animation cleanly on top.
"""
from copy import deepcopy
from pathlib import Path
import subprocess
import zipfile
from lxml import etree
from pptx import Presentation
import win32com.client

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "docs/presentation/Group11_eye_finalpresentation_original_style.pptx"
POSTER = ROOT / "docs/presentation/demo/poster.png"
SCRATCH = ROOT / ".build/integrate-remote-20261206-v2"
REMOTE_REF = "000abe4"
REMOTE_PPTX = "docs/presentation/Group11_eye_finalpresentation_original_style_animated.pptx"

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"

# Only Xinhao's slides (Slide 3 & Slide 4) notes are updated; all teammates' notes stay verbatim.
XINHAO_NOTES = {
    3: [
        ("Presenter and timing", [
            "~1:00–1:30 (~30 s) | Xinhao Jin — Method (Three Steps)",
        ]),
        ("Script", [
            "Thanks, Zihan. Our prototype is called GlauCoDoc — our team's glaucoma screening project under the broader Eye Sentinel initiative — and it solves this in three steps.",
            "First, choose a retake — GlauCoDoc guides staff to refocus, adjust exposure, or reframe, and keeps the clearest shot.",
            "[Click 1] Second, screen offline. Trained on over 15,000 photos, EfficientNet gives a baseline score and ResNet refines it — right on a regular PC.",
            "[Click 2] Third, send only the 10 percent most borderline or unreadable cases to an eye doctor.",
        ]),
        ("Click cues", [
            "Entry (~1:00): Step 01 (Choose a retake) visible.",
            "Click 1 (~1:13): Reveal Step 02 (Screen offline — EfficientNet-B0 + ResNet-50).",
            "Click 2 (~1:22): Reveal Step 03 (Prioritize review) + bottom scope lines.",
        ]),
        ("Technical details & Q&A preparation", [
            "Stage 1 (Retake guidance): localizes the optic disc, extracts 28 local features (brightness, sharpness, pixel distribution across 4 disc-neighborhood regions), and combines them with the fixed EfficientNet-B0 log-odds score and 1,280-D image embedding (PCA reduced to 32-D). A lightweight gradient-boosting action-value model (150 trees/head; 54 heads across 6 input/target combos x 3 actions x 3 seeds, trained on 767 AIROGS images / 3,068 scenarios / 24,544 states) predicts expected Brier-loss drop V_a(I) = E[L(y, p(I)) - L(y, p(I_next)) | I, a]. Keeping the single clearest photo outperformed multi-view fusion and 16- or 35-state joint planners.",
            "Stage 1 calibration & honest scope: real-pair photo ranking achieved 60/60 on Real Fundus and 17/18 on HRF (a fixed global quality cutoff calibrated on Real Fundus rejected all 18 reference-quality HRF photos). Scope note: the live GlauCoDoc workbench guides retakes using regional image-detail gain heads, while the screening-benefit policy was evaluated in replay (Slide 5).",
            "Stage 2 (Offline screening — EfficientNet-B0 + ResNet-50): at standard 320 px input, a frozen Robust EfficientNet-B0 outputs baseline logit z_0, and a field-adaptive ResNet-50 (ResGlobal-320 normally, or ResDisc-2.0x fallback if disc localization fails) applies a bounded residual update z = z_0 + 2.5 * tanh(Delta / 2.5) using 5 thumbnail-only metadata features (z_0, log image size, normalized disc diameter, fallback flag, high-res flag). Why bounded residual: cures clean-model overconfidence on degraded captures and mathematically certifies 0 binary flips whenever |z_0 - logit(tau_95)| >= 2.5 (frozen cutoff tau_95 = 0.735).",
            "Stage 2 training & compute: trained on 15,480 multi-source photos (+ 2,046 val) with strict patient- and pixel-disjoint splits, plus 1,000 updates of analytic paired-degradation fine-tuning (blur, uneven illumination, glare, colored haze; 0.25 clean-degraded consistency + 0.015 * Delta^2 calibration regularization; zero CoFe/ArcNet test-code exposure). Standard 320 px screening matched native high-res disc crops (321 errors each) and runs completely offline in 0.10 s/eye (102.6 ms/eye on a plain 4-thread CPU via portable ONNX bundle).",
            "Stage 3 (Specialist triage): ranks the top 10% borderline cases (borderline negative-call priority or bidirectional gray-zone uncertainty at tau_95 = 0.735) plus all persistently unreadable eyes into a local JSON review packet, reducing raw image uploads by ~90% compared to uploading every original.",
        ]),
        ("Sources", [
            "Eye Sentinel: Task-directed active acquisition (Dec 1, 2026); Certifiable zero-upload & Robust Stage-2 audit (Dec 2, 2026); Readiness review (Dec 3, 2026).",
        ]),
    ],
    4: [
        ("Presenter and timing", [
            "~1:30–2:02 (32 s) | Xinhao Jin — Method Demo (Static Fallback)",
        ]),
        ("Script", [
            "Let's see how GlauCoDoc works offline on a real eye. On the left, the first photo is blurry, scoring 11.6 out of 100. Instead of a generic warning, GlauCoDoc suggests refocusing as the top fix.",
            "On the right, a second existing photo of the same eye jumps to 86.2. GlauCoDoc screens it as negative and recommends routine follow-up. Next, Jax will share our results.",
        ]),
        ("Stage directions & click cues", [
            "No in-slide clicks. Point directly to the before/after retinal comparison and scores on this slide — do NOT alt-tab to an external browser during the 5-minute timer.",
        ]),
        ("Q&A preparation", [
            "Both images are existing same-eye clinical photos from Real Fundus sample ID refocus; predicted detail gains are Refocus +7.4 pts, Adjust exposure +3.0 pts, Framing +0.1 pts. First robust screening score is 0.123 (specialist review); second score is 0.001 (routine follow-up), cutoff 0.735.",
            "The separate 54-head task-value policy behind the 144-to-108 result is evaluated next on Slide 5.",
        ]),
        ("Sources", [
            "Actual local GlauCoDoc workbench /capture?lang=en (Real Fundus sample ID refocus).",
        ]),
    ],
}


def build_txbody(sections):
    tx = etree.Element(f"{{{P_NS}}}txBody")
    etree.SubElement(tx, f"{{{A_NS}}}bodyPr")
    etree.SubElement(tx, f"{{{A_NS}}}lstStyle")
    for s_idx, (heading, paragraphs) in enumerate(sections):
        if s_idx > 0:
            blank = etree.SubElement(tx, f"{{{A_NS}}}p")
            etree.SubElement(blank, f"{{{A_NS}}}endParaRPr", lang="en-US")
        hp = etree.SubElement(tx, f"{{{A_NS}}}p")
        hr = etree.SubElement(hp, f"{{{A_NS}}}r")
        etree.SubElement(hr, f"{{{A_NS}}}rPr", lang="en-US", b="1")
        ht = etree.SubElement(hr, f"{{{A_NS}}}t")
        ht.text = heading
        for text in paragraphs:
            p = etree.SubElement(tx, f"{{{A_NS}}}p")
            r = etree.SubElement(p, f"{{{A_NS}}}r")
            etree.SubElement(r, f"{{{A_NS}}}rPr", lang="en-US")
            t = etree.SubElement(r, f"{{{A_NS}}}t")
            t.text = text
    return tx


def update_notes_xml(raw_xml: bytes, sections) -> bytes:
    tree = etree.fromstring(raw_xml)
    body_shapes = tree.xpath(
        './/p:sp[p:nvSpPr/p:nvPr/p:ph[@type="body"]]',
        namespaces={"p": P_NS},
    )
    assert len(body_shapes) == 1, f"Expected 1 notes body placeholder, got {len(body_shapes)}"
    sp = body_shapes[0]
    old_tx = sp.find(f"{{{P_NS}}}txBody")
    assert old_tx is not None
    sp.replace(old_tx, build_txbody(sections))
    return etree.tostring(tree, encoding="UTF-8", xml_declaration=True, standalone=True)


def set_shape_box_and_style(sp, *, x=None, y=None, cx=None, cy=None, sz=None, bold=None, italic=None, color=None, text=None):
    off = sp.xpath('./*[local-name()="spPr"]/*[local-name()="xfrm"]/*[local-name()="off"]')[0]
    ext = sp.xpath('./*[local-name()="spPr"]/*[local-name()="xfrm"]/*[local-name()="ext"]')[0]
    if x is not None:
        off.set("x", str(x))
    if y is not None:
        off.set("y", str(y))
    if cx is not None:
        ext.set("cx", str(cx))
    if cy is not None:
        ext.set("cy", str(cy))
    for rpr in sp.xpath('.//*[local-name()="rPr" or local-name()="defRPr" or local-name()="endParaRPr"]'):
        if sz is not None:
            rpr.set("sz", str(sz))
        if bold is not None:
            rpr.set("b", "1" if bold else "0")
        if italic is not None:
            rpr.set("i", "1" if italic else "0")
        if color is not None:
            for clr in rpr.xpath('.//*[local-name()="srgbClr"]'):
                clr.set("val", color)
    if text is not None:
        t_nodes = sp.xpath('.//*[local-name()="t"]')
        assert len(t_nodes) >= 1
        t_nodes[0].text = text
        for extra in t_nodes[1:]:
            extra.text = ""


def clone_text_shape(template_sp, *, new_id: int, new_name: str, x: int, y: int, cx: int, cy: int,
                     sz: int, bold: bool, italic: bool, color: str, text: str):
    sp = deepcopy(template_sp)
    cnv = sp.xpath('./*[local-name()="nvSpPr"]/*[local-name()="cNvPr"]')[0]
    cnv.set("id", str(new_id))
    cnv.set("name", new_name)
    # Remove any duplicate creationId extension to keep OOXML clean.
    for ext_lst in list(cnv):
        cnv.remove(ext_lst)
    set_shape_box_and_style(sp, x=x, y=y, cx=cx, cy=cy, sz=sz, bold=bold, italic=italic, color=color, text=text)
    return sp


def update_slide1_cover(raw_xml: bytes) -> bytes:
    """Introduce GlauCoDoc on the shared cover slide while keeping Zihan's Slide 1 notes untouched."""
    tree = etree.fromstring(raw_xml)
    sp_tree = tree.xpath('.//*[local-name()="spTree"]')[0]
    by_name = {}
    for sp in sp_tree.xpath('./*[local-name()="sp"]'):
        cnv = sp.xpath('./*[local-name()="nvSpPr"]/*[local-name()="cNvPr"]')
        if cnv:
            by_name[cnv[0].get("name")] = sp

    # Slightly lift "One more photo" to create balanced breathing room for GlauCoDoc + Eye Sentinel note.
    set_shape_box_and_style(by_name["Title"], y=1260000)
    set_shape_box_and_style(by_name["Title continuation"], y=2145000)

    # Keep exact existing subtitle wording, refined to 18 pt so all lines sit comfortably above GROUP 11.
    subtitle_sp = by_name["Subtitle"]
    setting_sp = by_name["Setting"]
    set_shape_box_and_style(subtitle_sp, x=628650, y=3830000, cx=5000000, cy=320000, sz=1800)
    set_shape_box_and_style(setting_sp, x=628650, y=4145000, cx=5000000, cy=320000, sz=1800)

    # Add "Introducing GlauCoDoc" right under "One more photo" and small Eye Sentinel initiative note below.
    product_sp = clone_text_shape(
        subtitle_sp,
        new_id=4,
        new_name="Product name",
        x=628650,
        y=3340000,
        cx=5000000,
        cy=360000,
        sz=2200,
        bold=True,
        italic=False,
        color="285542",
        text="Introducing GlauCoDoc",
    )
    initiative_sp = clone_text_shape(
        subtitle_sp,
        new_id=12,
        new_name="Initiative note",
        x=628650,
        y=4575000,
        cx=5200000,
        cy=260000,
        sz=1250,
        bold=False,
        italic=True,
        color="6B7A72",
        text="Developed under the Eye Sentinel initiative",
    )

    sub_idx = list(sp_tree).index(subtitle_sp)
    sp_tree.insert(sub_idx, product_sp)
    set_idx = list(sp_tree).index(setting_sp)
    sp_tree.insert(set_idx + 1, initiative_sp)

    return etree.tostring(tree, encoding="UTF-8", xml_declaration=True, standalone=True)


def update_slide3_method(raw_xml: bytes) -> bytes:
    """Update product naming on Xinhao's Slide 3 without altering shape IDs or click animations."""
    tree = etree.fromstring(raw_xml)
    for sp in tree.xpath('.//*[local-name()="spTree"]/*[local-name()="sp"]'):
        cnv = sp.xpath('./*[local-name()="nvSpPr"]/*[local-name()="cNvPr"]')
        if not cnv:
            continue
        name = cnv[0].get("name")
        if name == "Current tools":
            set_shape_box_and_style(
                sp,
                text="The GlauCoDoc workbench suggests retakes based on expected image-detail gain.",
            )
        elif name == "Distinguishing design":
            set_shape_box_and_style(
                sp,
                text="In replay, GlauCoDoc ranked retakes by expected screening benefit.",
            )
    return etree.tostring(tree, encoding="UTF-8", xml_declaration=True, standalone=True)


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    remote_src = SCRATCH / f"remote_{REMOTE_REF}.pptx"
    remote_src.write_bytes(subprocess.check_output(["git", "show", f"{REMOTE_REF}:{REMOTE_PPTX}"]))

    # Start from remote 000abe4 verbatim (9 slides; keeps Slides 2, 5, 6, 7, 8, 9 & all teammate notes intact).
    # Swap Slide 4's embedded movie to static poster.png for the static fallback deck.
    prs = Presentation(remote_src)
    assert len(prs.slides) == 9, f"Expected 9 slides from {REMOTE_REF}, got {len(prs.slides)}"
    slide4 = prs.slides[3]
    movie = next(s for s in slide4.shapes if s.shape_type == 16)
    box = (movie.left, movie.top, movie.width, movie.height)
    movie._element.getparent().remove(movie._element)
    timing = slide4._element.find(f"{{{P_NS}}}timing")
    if timing is not None:
        slide4._element.remove(timing)
    pic = slide4.shapes.add_picture(str(POSTER), *box)
    pic.name = "Actual workbench comparison result"
    for shape in slide4.shapes:
        if shape.name == "Demo action":
            shape.text_frame.paragraphs[0].runs[0].text = "GlauCoDoc suggests refocusing, then screens the selected photo"
        elif shape.name == "Demo evidence scope":
            shape.text_frame.paragraphs[0].runs[0].text = "Real Fundus same-eye sample / Actual local workbench comparison result"

    intermediate = SCRATCH / "static_mid.pptx"
    prs.save(intermediate)

    # Apply surgical XML updates ONLY to Slide 1 (cover visual), Slide 3 (Xinhao), and Slide 3 & 4 notes.
    # Also strip removed media1.mp4 & its Slide 4 rels cleanly.
    target = SCRATCH / DECK.name
    with zipfile.ZipFile(intermediate) as old, zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as new:
        # Check which media parts are still referenced by Slide 4 after removing movie.
        slide4_xml = old.read("ppt/slides/slide4.xml")
        slide4_tree = etree.fromstring(slide4_xml)
        used_rids_s4 = set(slide4_tree.xpath('//@*[local-name()="embed" or local-name()="link"]'))

        s4_rels_tree = etree.fromstring(old.read("ppt/slides/_rels/slide4.xml.rels"))
        removed_media = set()
        for rel in list(s4_rels_tree):
            tgt = rel.get("Target") or ""
            rid = rel.get("Id")
            if "media1.mp4" in tgt:
                s4_rels_tree.remove(rel)
                removed_media.add("ppt/media/media1.mp4")
            elif tgt.startswith("../media/") and rid not in used_rids_s4:
                s4_rels_tree.remove(rel)
                removed_media.add("ppt/" + tgt.lstrip("../"))
        clean_s4_rels = etree.tostring(s4_rels_tree, encoding="UTF-8", xml_declaration=True, standalone=True)

        # Ensure we only drop media not referenced by any other slide.
        other_refs = set()
        for info in old.infolist():
            if info.filename.endswith(".rels") and info.filename != "ppt/slides/_rels/slide4.xml.rels":
                rt = etree.fromstring(old.read(info.filename))
                for rel in rt:
                    tgt = rel.get("Target") or ""
                    if "media/" in tgt:
                        other_refs.add("ppt/media/" + tgt.rsplit("media/", 1)[1])
        drop_media = removed_media - other_refs

        for info in old.infolist():
            if info.filename in drop_media:
                continue
            content = old.read(info.filename)
            if info.filename == "ppt/slides/_rels/slide4.xml.rels":
                content = clean_s4_rels
            elif info.filename == "[Content_Types].xml":
                ct_tree = etree.fromstring(content)
                for node in list(ct_tree):
                    if node.get("Extension") == "mp4":
                        ct_tree.remove(node)
                content = etree.tostring(ct_tree, encoding="UTF-8", xml_declaration=True, standalone=True)
            elif info.filename == "ppt/slides/slide1.xml":
                content = update_slide1_cover(content)
            elif info.filename == "ppt/slides/slide3.xml":
                content = update_slide3_method(content)
            else:
                for idx, sections in XINHAO_NOTES.items():
                    if info.filename == f"ppt/notesSlides/notesSlide{idx}.xml":
                        content = update_notes_xml(content, sections)
                        break
            new.writestr(info, content)

    target.replace(DECK)
    powerpoint = win32com.client.Dispatch("PowerPoint.Application")
    deck = powerpoint.Presentations.Open(str(DECK), 0, 0, 0)
    try:
        deck.SaveAs(str(DECK.with_suffix(".pdf")), 32)
    finally:
        deck.Close()
    print("Built 9-slide static deck on 000abe4 with GlauCoDoc updates:", DECK, flush=True)


if __name__ == "__main__":
    main()

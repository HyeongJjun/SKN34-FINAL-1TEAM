"""21쪽 시연 영상을 발표 때 전체 화면으로 재생(PowerPoint '전체 화면 재생' = p:video fullScrn="1").

python fullscr.py <pptx> [쪽=21]
"""
import sys

from pptx import Presentation

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def main(path, no=21):
    prs = Presentation(path)
    s = list(prs.slides)[no - 1]
    vids = s._element.findall(f".//{P}timing//{P}video")
    assert len(vids) == 1, len(vids)
    vids[0].attrib.pop("fullScr", None)  # 예전에 잘못 넣은 이름
    vids[0].set("fullScrn", "1")
    tf = s.notes_slide.notes_text_frame
    old, new = "[영상 재생 → 끝나면 넘김]", "[영상 누르기 → 전체 화면으로 재생 · 끝나면 이 장으로 돌아옴 → 넘김]"
    if old in tf.text:
        tf.text = tf.text.replace(old, new)
    prs.save(path)
    print("ok", no)


if __name__ == "__main__":
    main(sys.argv[1], *(int(x) for x in sys.argv[2:]))

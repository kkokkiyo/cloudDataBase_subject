"""Add project figures to the AWS coursework build of the upstream portfolio."""
import argparse
from pathlib import Path


FIGURES = {
    "safelift-xr": """
    <figure class="my-6" data-course-project-figure>
      <img src="/project-media/safelift-demo.webp" width="458" height="430"
           class="mx-auto block max-w-full rounded-xl" loading="lazy" decoding="async"
           alt="SafeLift XR 시연. 서 있는 자세와 스쿼트 자세의 실제 화면이 Unity 아바타의 자세 및 판정 결과와 나란히 표시된다.">
      <figcaption class="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
        SafeLift XR 시연 화면. 사용자 자세와 Unity 아바타 피드백을 비교했다.
      </figcaption>
    </figure>""",
    "lg-aimers": """
    <figure class="my-6" data-course-project-figure>
      <img src="https://www.lgresearch.ai/data/upload/image/blog/dd_0c4ddea51.png"
           class="mx-auto block max-w-full rounded-xl" loading="lazy" decoding="async"
           alt="LG Aimers 8기 오프라인 해커톤 현장">
      <figcaption class="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
        LG Aimers 8기 해커톤 행사 사진.
        <a class="underline" href="https://www.lgresearch.ai/news/view?seq=638">출처 LG AI연구원</a>
      </figcaption>
    </figure>""",
}


def add_figures(dist):
    for slug, figure in FIGURES.items():
        page = dist / "projects" / slug / "index.html"
        html = page.read_text(encoding="utf-8")
        if "data-course-project-figure" in html:
            continue
        article = html.index("<article", html.index("<main"))
        figures_at = html.index("<dl ", html.index("</h1>", article))
        if figures_at >= html.index("</article>", article):
            raise ValueError(f"Project overview is missing in {page}")
        page.write_text(html[:figures_at] + figure + html[figures_at:], encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    add_figures(parser.parse_args().dist)

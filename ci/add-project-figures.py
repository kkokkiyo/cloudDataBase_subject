"""Add project figures to the AWS coursework build of the upstream portfolio."""
import argparse
from html import escape
import json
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


def add_project_details(dist):
    data = json.loads((dist / "data" / "portfolio.json").read_text(encoding="utf-8"))
    for project in data["projects"]:
        slug = project["project_id"]
        page = dist / "projects" / slug / "index.html"
        html = page.read_text(encoding="utf-8")
        if "data-course-project-details" in html:
            continue
        article = html.index("<article", html.index("<main"))
        insertion = html.index("</h1>", article) + len("</h1>")
        panel = f"""
    <section class="my-6 rounded-xl border p-5" data-course-project-details="{escape(slug, quote=True)}"
             aria-labelledby="project-db-heading">
      <h2 id="project-db-heading">프로젝트 개요</h2>
      <p role="status" data-project-status>프로젝트 데이터 조회 중</p>
      <dl hidden data-project-record>
        <dt>프로젝트</dt><dd data-project-field="title"></dd>
        <dt>분야</dt><dd data-project-field="field"></dd>
        <dt>기간</dt><dd data-project-field="period"></dd>
        <dt>목표</dt><dd data-project-field="summary"></dd>
        <dt>담당 역할</dt><dd data-project-field="role"></dd>
      </dl>
    </section>
    <script type="module" src="/project-media/project-details.js"></script>
"""
        page.write_text(html[:insertion] + panel + html[insertion:], encoding="utf-8")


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
    arguments = parser.parse_args()
    add_figures(arguments.dist)
    add_project_details(arguments.dist)

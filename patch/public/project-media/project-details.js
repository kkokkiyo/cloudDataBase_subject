const panel = document.querySelector("[data-course-project-details]");

if (panel) {
  const projectId = panel.dataset.courseProjectDetails;
  const status = panel.querySelector("[data-project-status]");
  const details = panel.querySelector("[data-project-record]");
  try {
    const configuration = await fetch("/data/runtime-config.json", { cache: "no-store" });
    if (!configuration.ok) throw new Error("Missing runtime configuration");
    const { projectApiUrl } = await configuration.json();
    if (!projectApiUrl) throw new Error("Missing project API URL");

    const url = projectApiUrl.replace(/\/$/, "") + "/projects/" + encodeURIComponent(projectId);
    const response = await fetch(url);
    if (!response.ok) throw new Error("Project API returned " + response.status);
    const { project } = await response.json();
    if (project?.project_id !== projectId) throw new Error("Unexpected project response");

    for (const field of details.querySelectorAll("[data-project-field]")) {
      field.textContent = project[field.dataset.projectField] ?? "";
    }
    details.hidden = false;
    status.textContent = "AWS DynamoDB 상세 조회 성공";
  } catch {
    status.textContent = "프로젝트 데이터 조회 API에 연결할 수 없습니다.";
  }
}

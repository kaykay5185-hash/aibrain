const reportForm = document.querySelector("#report-form");

if (reportForm) {
    reportForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const issue = document.querySelector("#issue").value.trim();
        const reporter = document.querySelector("#reporter").value.trim() || "App user";
        const status = document.querySelector("#report-status");
        if (!issue) return;

        const subject = encodeURIComponent("New report from AiBrainApp2");
        const body = encodeURIComponent(`Reported by: ${reporter}\n\n${issue}`);
        status.textContent = "Your email app should open with the report ready to send.";
        window.location.href = `mailto:kaykay5185@gmail.com?subject=${subject}&body=${body}`;
    });
}

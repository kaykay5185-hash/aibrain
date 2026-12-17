async function readJson(response) {
    try {
        return await response.json();
    } catch {
        throw new Error("The server did not answer correctly. Please try again later.");
    }
}

const reportForm = document.querySelector("#report-form");

if (reportForm) {
    reportForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const issue = document.querySelector("#issue").value.trim();
        const reporter = document.querySelector("#reporter")?.value.trim() || "";
        const status = document.querySelector("#report-status");
        const submitButton = reportForm.querySelector("button[type='submit']");
        submitButton.disabled = true;
        status.textContent = "Sending report...";

        try {
            const response = await fetch("/api/send-report", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ issue, reporter })
            });
            const result = await readJson(response);
            if (!response.ok) {
                const error = new Error(result.error || "Could not send the report.");
                throw error;
            }
            status.textContent = "Report sent. Thank you!";
            reportForm.reset();
        } catch (error) {
            status.textContent = error.message || "Could not send the report. Please try again.";
        } finally {
            submitButton.disabled = false;
        }
    });
}

const videosGrid = document.querySelector("#youtube-videos");

function formatCount(value) {
    return value == null ? "Not public" : new Intl.NumberFormat().format(Number(value));
}

function makeVideoCard(video) {
    const watchUrl = `https://www.youtube.com/watch?v=${encodeURIComponent(video.id)}`;
    const card = document.createElement("article");
    card.className = "youtube-video-card";

    const thumbnailLink = document.createElement("a");
    thumbnailLink.href = watchUrl;
    thumbnailLink.target = "_blank";
    thumbnailLink.rel = "noopener noreferrer";
    thumbnailLink.className = "video-thumbnail-link";

    const thumbnail = document.createElement("img");
    thumbnail.src = video.thumbnail;
    thumbnail.alt = `Thumbnail for ${video.title}`;
    thumbnail.loading = "lazy";
    thumbnailLink.append(thumbnail);

    const title = document.createElement("h2");
    const titleLink = document.createElement("a");
    titleLink.href = watchUrl;
    titleLink.target = "_blank";
    titleLink.rel = "noopener noreferrer";
    titleLink.textContent = video.title;
    title.append(titleLink);

    const stats = document.createElement("p");
    stats.className = "video-stats";
    stats.textContent = `Views: ${formatCount(video.viewCount)} · Likes: ${formatCount(video.likeCount)} · Comments: ${formatCount(video.commentCount)}`;

    const actions = document.createElement("div");
    actions.className = "video-actions";
    const likeLink = document.createElement("a");
    likeLink.className = "video-button";
    likeLink.href = watchUrl;
    likeLink.target = "_blank";
    likeLink.rel = "noopener noreferrer";
    likeLink.textContent = "Like on YouTube";

    const commentForm = document.createElement("form");
    commentForm.className = "video-comment-form";
    const commentInput = document.createElement("input");
    commentInput.type = "text";
    commentInput.maxLength = 1000;
    commentInput.placeholder = "Write a comment...";
    commentInput.setAttribute("aria-label", `Comment on ${video.title}`);
    commentInput.required = true;
    const commentButton = document.createElement("button");
    commentButton.type = "submit";
    commentButton.textContent = "Open to comment";
    const commentStatus = document.createElement("p");
    commentStatus.className = "comment-status";
    commentStatus.setAttribute("role", "status");

    commentForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const comment = commentInput.value.trim();
        if (!comment) return;
        window.open(watchUrl, "_blank", "noopener,noreferrer");
        try {
            await navigator.clipboard.writeText(comment);
            commentStatus.textContent = "Comment copied. Paste it into YouTube, then post it there.";
        } catch {
            commentStatus.textContent = "YouTube opened. Copy your comment here, then paste and post it there.";
            commentInput.focus();
            commentInput.select();
        }
    });

    commentForm.append(commentInput, commentButton, commentStatus);
    actions.append(likeLink, commentForm);
    card.append(thumbnailLink, title, stats, actions);
    return card;
}

async function loadChannelVideos() {
    if (!videosGrid) return;
    const status = document.querySelector("#videos-status");
    try {
        const response = await fetch("/api/youtube-videos");
        const data = await readJson(response);
        if (!response.ok) throw new Error(data.error || "Could not load videos.");
        document.querySelector("#channel-title").textContent = `${data.channelTitle} videos`;
        videosGrid.replaceChildren(...data.videos.map(makeVideoCard));
        status.textContent = data.videos.length
            ? `Showing ${data.videos.length} public videos.`
            : "No public videos were found on this channel.";
    } catch (error) {
        status.textContent = error.message || "Could not load videos. Please try again.";
    }
}

loadChannelVideos();


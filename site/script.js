document.getElementById("year").textContent = new Date().getFullYear();

const visitorCount = document.getElementById("visitor-count");
const counterUrl = window.RESUME_CONFIG?.counterUrl;

if (counterUrl && window.location.protocol !== "file:") {
  fetch(counterUrl, { method: "POST", cache: "no-store" })
    .then((response) => {
      if (!response.ok) throw new Error("Counter request failed");
      return response.json();
    })
    .then((data) => {
      if (!Number.isSafeInteger(data.count) || data.count < 0) throw new Error("Invalid count");
      visitorCount.textContent = `${data.count.toLocaleString()} VISITS`;
    })
    .catch(() => {
      visitorCount.textContent = "VISITOR COUNT UNAVAILABLE";
    });
}
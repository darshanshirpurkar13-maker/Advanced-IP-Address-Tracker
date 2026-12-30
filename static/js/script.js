
// Show / Hide Password

const passwordInput = document.getElementById("password");
const showPassword = document.getElementById("showPassword");

if (passwordInput && showPassword) {
    showPassword.addEventListener("change", function () {
        passwordInput.type = this.checked ? "text" : "password";
    });
}


// IP ADDRESS TRACKER - ADVANCED DETAILS

function escapeHTML(value) {
    return String(value ?? "Unavailable").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

async function trackIP() {

    const ip = document.getElementById("ipInput").value.trim();
    const result = document.getElementById("result");

    if (!ip) {
        result.textContent = "Please enter an IP address.";
        return;
    }

    result.textContent = "Fetching IP information...";

    try {

        const response = await fetch(
            `/api/track?ip=${encodeURIComponent(ip)}`
        );

        const data = await response.json();

        if (!response.ok) {
            result.textContent = data.error || "IP lookup failed.";
            return;
        }

        const details = [
            ["IP Address", data.ip],
            ["IP Version", data.ip_type],
            ["Country", data.country],
            ["Country Code", data.country_code],
            ["Continent", data.continent],
            ["City", data.city],
            ["Region", data.region],
            ["Postal Code", data.postal],
            ["Capital City", data.capital],
            ["ISP", data.isp],
            ["Organization", data.organization],
            ["ASN", data.asn],
            ["Domain", data.domain],
            ["Timezone", data.timezone],
            ["Latitude", data.latitude],
            ["Longitude", data.longitude]
        ];

        result.innerHTML = `
            <h3>Advanced IP Tracking Results</h3>

            <div class="country-flag">
    <img
        src="${escapeHTML(data.flag_url || "")}"
        alt="Country Flag"
        class="country-flag-image"
    >
    <strong>${escapeHTML(data.country || "Unknown")}</strong>
</div>
            <div class="ip-details">
                ${details.map(([label, value]) => `
                    <p>
                        <b>${escapeHTML(label)}:</b>
                        ${escapeHTML(value)}
                    </p>
                `).join("")}
                </div>
                <button class="copy-details-btn" onclick="copyIPDetails()">
    Copy IP Details
</button>
        `;

        // UPDATE MAP
        showIPMap(data.latitude, data.longitude, data.ip);

    } catch (error) {

        console.error("IP Tracker Error:", error);
        result.textContent = "Unable to connect to the server.";

    }
}

async function copyIPDetails() {

    const details = document.querySelector(".ip-details");

    if (!details) {
        return;
    }

    const text = details.innerText;

    try {
        await navigator.clipboard.writeText(text);
        alert("IP details copied successfully!");
    } catch (error) {
        alert("Unable to copy IP details.");
    }
}


// IP LOCATION MAP

let ipMap = null;
let ipMarker = null;

function showIPMap(latitude, longitude, ip) {

    if (
        latitude === null || longitude === null ||
        latitude === undefined || longitude === undefined
    ) {
        return;
    }

    const lat = Number(latitude);
    const lon = Number(longitude);

    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
        return;
    }

    // GOOGLE MAPS LINK
    const mapElement = document.getElementById("ipMap");

    if (mapElement) {

        let googleLink = document.getElementById("googleMapsLink");

        if (!googleLink) {
            googleLink = document.createElement("a");
            googleLink.id = "googleMapsLink";
            googleLink.className = "google-maps-btn";
            googleLink.target = "_blank";
            googleLink.rel = "noopener noreferrer";

            mapElement.insertAdjacentElement("afterend", googleLink);
        }

        googleLink.href =
            `https://www.google.com/maps?q=${lat},${lon}`;

        googleLink.textContent = "Open Approximate Location in Google Maps";
    }

    // CREATE MAP
    if (ipMap === null) {

        ipMap = L.map("ipMap").setView([lat, lon], 10);

        L.tileLayer(
            "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
            {
                attribution: "&copy; OpenStreetMap contributors"
            }
        ).addTo(ipMap);

    } else {

        ipMap.setView([lat, lon], 10);

    }

    // UPDATE MARKER
    if (ipMarker !== null) {
        ipMap.removeLayer(ipMarker);
    }

    ipMarker = L.marker([lat, lon])
        .addTo(ipMap)
        .bindPopup("Approximate location for IP: " + ip)
        .openPopup();

    setTimeout(function () {
        ipMap.invalidateSize();
    }, 200);
}

// COUNTRY-WISE SEARCH ANALYTICS CHART

document.addEventListener("DOMContentLoaded", function () {

    const chartCanvas = document.getElementById("countryChart");
    const dataElement = document.getElementById("country-data");
    const emptyMessage = document.getElementById("emptyChartMessage");

    if (!chartCanvas || !dataElement) {
        return;
    }

    let countryData = [];

    try {
        countryData = JSON.parse(dataElement.textContent);
    } catch (error) {
        console.error("Country data error:", error);
        return;
    }

    if (!countryData || countryData.length === 0) {
        if (emptyMessage) {
            emptyMessage.style.display = "block";
        }
        return;
    }

    const countries = countryData.map(item => item.country);
    const searchCounts = countryData.map(item => item.total);

    new Chart(chartCanvas, {
        type: "bar",

        data: {
            labels: countries,
            datasets: [{
                label: "Total IP Searches",
                data: searchCounts,
                backgroundColor: "#22d3ee",
                borderColor: "#0891b2",
                borderWidth: 1,
                borderRadius: 6
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    labels: {
                        color: "#f8fafc"
                    }
                }
            },

            scales: {
                x: {
                    ticks: { color: "#b8b8c5" },
                    grid: {
                        color: "rgba(255,255,255,0.05)"
                    }
                },

                y: {
                    beginAtZero: true,
                    ticks: {
                        color: "#b8b8c5",
                        precision: 0
                    },
                    grid: {
                        color: "rgba(255,255,255,0.08)"
                    }
                }
            }
        }
    });

});

// LOAD IP FROM SEARCH HISTORY

function loadHistoryIP(ip) {

    const ipInput = document.getElementById("ipInput");

    if (!ipInput) {
        return;
    }

    ipInput.value = ip;

    ipInput.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

    trackIP();
}
// COUNTRY-WISE PIE CHART

document.addEventListener("DOMContentLoaded", function () {

    const pieCanvas = document.getElementById("countryPieChart");
    const pieDataElement = document.getElementById("country-data");

    if (!pieCanvas || !pieDataElement || typeof Chart === "undefined") {
        return;
    }

    let pieCountryData = [];

    try {
        pieCountryData = JSON.parse(pieDataElement.textContent);
    } catch (error) {
        console.error("Pie chart data error:", error);
        return;
    }

    if (pieCountryData.length === 0) {
        return;
    }

    new Chart(pieCanvas, {

        type: "pie",

        data: {
            labels: pieCountryData.map(item => item.country),

            datasets: [{
                data: pieCountryData.map(item => item.total),

                backgroundColor: [
                    "#22d3ee",
                    "#3b82f6",
                    "#8b5cf6",
                    "#14b8a6",
                    "#f59e0b",
                    "#ec4899"
                ],

                borderColor: "#1c2333",
                borderWidth: 3
            }]
        },

       options: {
    responsive: true,
    maintainAspectRatio: false,

    plugins: {
        legend: {
            position: "bottom",
            labels: {
                color: "#f8fafc",
                padding: 18
            }
        },

        tooltip: {
            callbacks: {
                label: function(context) {

                    const total = context.dataset.data.reduce(
                        (sum, value) => sum + value, 0
                    );

                    const count = context.raw;
                    const percentage = ((count / total) * 100).toFixed(1);

                    return context.label + ": " +
                        count + " searches (" +
                        percentage + "%)";
                }
            }
        }
    }
}

    });

});

// IP VERSION DISTRIBUTION CHART

document.addEventListener("DOMContentLoaded", function () {

    const versionCanvas = document.getElementById("ipVersionChart");

    if (!versionCanvas || typeof Chart === "undefined") {
        return;
    }

    const versionDataElement = document.getElementById("ip-version-data");

    if (!versionDataElement) {
        return;
    }

    let versionData = [];

    try {
        versionData = JSON.parse(versionDataElement.textContent);
    } catch (error) {
        console.error("IP version data error:", error);
        return;
    }

    const ipv4 = versionData.find(item => item.version === "IPv4")?.total || 0;
    const ipv6 = versionData.find(item => item.version === "IPv6")?.total || 0;

    new Chart(versionCanvas, {

        type: "doughnut",

        data: {
            labels: ["IPv4", "IPv6"],

            datasets: [{
                data: [ipv4, ipv6],
                backgroundColor: ["#22d3ee", "#8b5cf6"],
                borderColor: "#1c2333",
                borderWidth: 3
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        color: "#f8fafc",
                        padding: 18
                    }
                }
            }
        }

    });

});
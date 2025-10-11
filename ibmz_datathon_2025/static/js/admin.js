document.addEventListener('DOMContentLoaded', function() {
            const sidebarLinks = document.querySelectorAll('.sidebar-link');
            const contentSections = document.querySelectorAll('.content-section');
            const pageTitle = document.getElementById('page-title');
            
            const dashboardData = {
                latency: [2.5, 2.3, 1.8, 1.5, 1.2, 1.3, 1.4], // seconds
                ranking: [35, 45, 15, 5], // A, B, C, D (High, Mid, Low, Unsafe)
                dataFeeds: [
                    { source: 'OurAirports', category: 'Airport & Facility Data', status: 'Active', update: '5 min ago', action: 'Sync' },
                    { source: 'OpenWeatherMap', category: 'Real-time Weather Data', status: 'Active', update: '1 min ago', action: 'Sync' },
                    { source: 'Digital Elevation Models', category: 'Geospatial & Terrain Data', status: 'Active', update: '1 day ago', action: 'Update' },
                    { source: 'NTSB/FAA Incidents', category: 'Historical & Safety Data', status: 'Paused', update: '1 month ago', action: 'Run Analysis' }
                ],
                riskWeights: [
                    { factor: 'Runway Length', weight: 25 },
                    { factor: 'Crosswind Component', weight: 35 },
                    { factor: 'Terrain Clearance', weight: 20 },
                    { factor: 'Emergency Services Proximity', weight: 10 },
                    { factor: 'Facility Type/Lights', weight: 10 }
                ],
                admins: [
                    { id: 'pilot_a745', role: 'Super Admin', login: 'Just now' },
                    { id: 'maintenance_b01', role: 'Data Analyst', login: '2 hours ago' },
                    { id: 'safety_mgr_x99', role: 'Security Manager', login: '1 day ago' },
                ],
                fleet: [
                    { tail: 'N123VR', model: 'Boeing 737 MAX', profile: '737-GEN4', activity: 'Active Flight' },
                    { tail: 'N456VR', model: 'Airbus A320neo', profile: 'A320-NEO-V3', activity: 'Maintenance' },
                    { tail: 'N789VR', model: 'Gulfstream G650', profile: 'G650-BETA', activity: 'Offline' },
                ]
            };
            
            let latencyChartInstance, rankingChartInstance;

            // Global mock action function to replace alert()
            window.mockAction = function(action) {
                const actionElement = document.createElement('div');
                actionElement.className = 'fixed top-4 right-4 bg-teal-500 text-white p-4 rounded-lg shadow-xl transition-opacity duration-300';
                actionElement.innerHTML = `<strong>Action Simulated:</strong> ${action}`;
                document.body.appendChild(actionElement);
                setTimeout(() => {
                    actionElement.style.opacity = '0';
                    actionElement.addEventListener('transitionend', () => actionElement.remove());
                }, 2000);
            };

            function initCharts() {
                // Latency Chart
                const latencyCtx = document.getElementById('latencyChart').getContext('2d');
                latencyChartInstance = new Chart(latencyCtx, {
                    type: 'line',
                    data: {
                        labels: ['Day -6', 'Day -5', 'Day -4', 'Day -3', 'Day -2', 'Yesterday', 'Today'],
                        datasets: [{
                            label: 'Average Latency (sec)',
                            data: dashboardData.latency,
                            borderColor: '#0d9488',
                            backgroundColor: 'rgba(13, 148, 136, 0.1)',
                            fill: true,
                            tension: 0.4,
                            pointRadius: 5
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            title: { display: false }
                        },
                        scales: {
                            y: { beginAtZero: false, title: { display: true, text: 'Seconds' } }
                        }
                    }
                });

                // Ranking Chart (Doughnut)
                const rankingCtx = document.getElementById('rankingChart').getContext('2d');
                rankingChartInstance = new Chart(rankingCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['A (Highest Safety)', 'B (Moderate Safety)', 'C (Low Safety)', 'D (Unsafe)'],
                        datasets: [{
                            label: 'Ranking Distribution (%)',
                            data: dashboardData.ranking,
                            backgroundColor: ['#0d9488', '#34d399', '#fcd34d', '#ef4444'],
                            hoverOffset: 4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            title: { display: false },
                            legend: { position: 'right' }
                        }
                    }
                });
            }

            function updateRiskWeights() {
                const controlsContainer = document.getElementById('weighting-controls');
                controlsContainer.innerHTML = ''; // Clear previous

                dashboardData.riskWeights.forEach((item, index) => {
                    const controlHtml = `
                        <div class="space-y-2 p-3 border rounded-lg border-gray-200">
                            <label for="weight-${index}" class="block text-sm font-medium text-gray-700 flex justify-between">
                                <span>${item.factor}</span>
                                <span id="weight-value-${index}" class="font-semibold text-teal-600">${item.weight}%</span>
                            </label>
                            <input type="range" id="weight-${index}" min="0" max="100" value="${item.weight}" data-index="${index}"
                                class="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer range-lg" 
                                style="background-color: #a7f3d0; accent-color: #0d9488;">
                        </div>
                    `;
                    controlsContainer.insertAdjacentHTML('beforeend', controlHtml);
                });

                document.querySelectorAll('#weighting-controls input[type="range"]').forEach(input => {
                    input.addEventListener('input', (e) => {
                        const index = parseInt(e.target.dataset.index);
                        const newWeight = parseInt(e.target.value);
                        
                        // Update the local data and UI value
                        dashboardData.riskWeights[index].weight = newWeight;
                        document.getElementById(`weight-value-${index}`).textContent = `${newWeight}%`;
                        
                        updateTotalWeight();
                    });
                });
                updateTotalWeight();
            }

            function updateTotalWeight() {
                 const totalWeight = dashboardData.riskWeights.reduce((sum, w) => sum + w.weight, 0);
                 let totalDiv = document.getElementById('total-weight-display');
                 if (!totalDiv) {
                     document.getElementById('weighting-controls').insertAdjacentHTML('afterend', `<div id="total-weight-display" class="mt-4 p-3 font-bold text-center rounded-lg"></div>`);
                     totalDiv = document.getElementById('total-weight-display');
                 }
                 
                 if (totalWeight === 100) {
                     totalDiv.className = 'mt-4 p-3 font-bold text-center rounded-lg bg-green-100 text-green-700';
                     totalDiv.innerHTML = `Total Weight: ${totalWeight}% - <span class="font-semibold">&#10003; Valid</span>`;
                     document.getElementById('save-weights-btn').disabled = false;
                     document.getElementById('system-status').textContent = '⬤ Operational';
                     document.getElementById('system-status').className = 'font-semibold text-green-600';
                 } else {
                     totalDiv.className = 'mt-4 p-3 font-bold text-center rounded-lg bg-red-100 text-red-700';
                     totalDiv.innerHTML = `Total Weight: ${totalWeight}% - <span class="font-semibold">&#10007; WARNING: Must equal 100%</span>`;
                     document.getElementById('save-weights-btn').disabled = true;
                     document.getElementById('system-status').textContent = '⬤ Configuration Error';
                     document.getElementById('system-status').className = 'font-semibold text-red-600';
                 }
            }

            function populateDataFeeds() {
                const tableBody = document.getElementById('data-feeds-table');
                tableBody.innerHTML = '';
                
                dashboardData.dataFeeds.forEach(item => {
                    const statusClass = item.status === 'Active' ? 'text-green-600' : (item.status === 'Paused' ? 'text-yellow-600' : 'text-red-600');
                    const buttonClass = item.action.includes('Sync') ? 'bg-teal-500 hover:bg-teal-600' : 'bg-blue-500 hover:bg-blue-600';
                    
                    const row = `
                        <tr>
                            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${item.source}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">${item.category}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-sm font-semibold ${statusClass}">${item.status}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">${item.update}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                                <button onclick="mockAction('Simulating ${item.action} for ${item.source}')" class="text-white ${buttonClass} py-1 px-3 rounded-full text-xs transition-colors">${item.action}</button>
                            </td>
                        </tr>
                    `;
                    tableBody.insertAdjacentHTML('beforeend', row);
                });
            }
            
            

           

            function switchTab(tabId) {
                // Update Sidebar Links
                sidebarLinks.forEach(link => {
                    link.classList.remove('active');
                    if (link.dataset.tab === tabId) {
                        link.classList.add('active');
                    }
                });

                // Update Content Sections
                contentSections.forEach(section => {
                    section.classList.remove('active');
                    if (section.id === tabId) {
                        section.classList.add('active');
                    }
                });

                // Update Header Title and Populate Data
                if (tabId === 'dashboard') pageTitle.textContent = 'Dashboard';
                if (tabId === 'data-feeds') {
                    pageTitle.textContent = 'Data Feeds';
                    populateDataFeeds();
                }
                if (tabId === 'risk-model') {
                    pageTitle.textContent = 'Risk Model Configuration';
                    updateRiskWeights();
                }
                if (tabId === 'management') {
                    pageTitle.textContent = 'User & Fleet Management';
                    // Ensure the correct management sub-tab is active and populated on entry
                    const activeSubTab = document.querySelector('#management .sub-tab-button.active');
                    const activeTableId = activeSubTab ? activeSubTab.dataset.table : 'admins';
                    switchManagementTab(activeTableId);
                }
            }
            
            function switchManagementTab(tableId) {
                const subTabs = document.querySelectorAll('#management .sub-tab-button');
                const tableContents = document.querySelectorAll('#management .data-table-content');

                subTabs.forEach(tab => tab.classList.remove('active'));
                tableContents.forEach(content => content.classList.remove('active'));

                document.querySelector(`#management [data-table="${tableId}"]`).classList.add('active');
                document.getElementById(`${tableId}-table-content`).classList.add('active');
                

                
            }


            // Initial setup
            initCharts();
            updateRiskWeights(); // Initialize weights section
            populateDataFeeds(); // Initialize data feeds
            switchTab('dashboard'); // Default to dashboard

            // Event Listeners for Sidebar
            sidebarLinks.forEach(link => {
                link.addEventListener('click', function(e) {
                    e.preventDefault();
                    switchTab(this.dataset.tab);
                });
            });
            
            // Event Listeners for Management Sub-Tabs
            document.getElementById('tab-admins').addEventListener('click', () => switchManagementTab('admins'));
            document.getElementById('tab-fleet').addEventListener('click', () => switchManagementTab('fleet'));

            // Mock Save Button Logic (using mockAction instead of alert)
            document.getElementById('save-weights-btn').addEventListener('click', () => {
                if (dashboardData.riskWeights.reduce((sum, w) => sum + w.weight, 0) === 100) {
                    mockAction('Risk Model Configuration Saved Successfully!');
                } else {
                    mockAction('Cannot save: Total weight must equal 100%.');
                }
            });
        });

        // === POPUP HANDLER ===
const popupModal = document.getElementById('popup-modal');
const popupTitle = document.getElementById('popup-title');
const popupForm = document.getElementById('popup-form');
const cancelPopup = document.getElementById('cancel-popup');
const savePopup = document.getElementById('save-popup');

function openPopup(type, mode = 'add', data = {}) {
  popupModal.classList.remove('hidden');
  popupForm.innerHTML = ''; // clear old form

  const inputStyle =
    "mt-1 w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-teal-500 focus:border-teal-500 outline-none transition";

  if (type === 'admin') {
    popupTitle.textContent = mode === 'add' ? 'Add New Admin' : 'Modify Admin';
    popupForm.innerHTML = `
      <div>
        <label class="block text-sm font-medium text-gray-700">Employee ID</label>
        <input name="EID" type="text" id="admin-id" value="${data.EID || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Name</label>
        <input name="name" type="text" id="admin-name" value="${data.Name || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Email</label>
        <input name="email_admin" type="email" id="admin-email" value="${data.Email || ''}" class="${inputStyle}">
      </div>
      ${
        mode === 'add'
          ? `<div>
              <label class="block text-sm font-medium text-gray-700">Password</label>
              <input name="admin_password" type="password" id="admin-password" class="${inputStyle}">
            </div>`
          : ''
      }
    `;
  } else if (type === 'fleet') {
    popupTitle.textContent = mode === 'add' ? 'Add New Aircraft' : 'Modify Aircraft';
    popupForm.innerHTML = `
      <div>
        <label class="block text-sm font-medium text-gray-700">Company Code</label>
        <input name="c_code" type="text" id="fleet-code" value="${data.c_code || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Company Name</label>
        <input name="c_name" type="text" id="fleet-name" value="${data.c_name || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Flight Type</label>
        <input name="f_type" type="text" id="fleet-type" value="${data.flight_type || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Email</label>
        <input name="fleet_email" type="email" id="fleet-email" value="${data.c_email || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Model</label>
        <input name="f_model" type="text" id="fleet-model" value="${data.flight_model || ''}" class="${inputStyle}">
      </div>
      <div>
        <label class="block text-sm font-medium text-gray-700">Flight No</label>
        <input name="f_no" type="text" id="fleet-no" value="${data.flight_no || ''}" class="${inputStyle}">
      </div>
      ${
        mode === 'add'
          ? `<div>
              <label class="block text-sm font-medium text-gray-700">Password</label>
              <input name="f_password" type="password" id="fleet-password" class="${inputStyle}">
            </div>`
          : ''
      }
    `;
  }

  // Dynamic save/update button text
  savePopup.textContent = mode === 'add' ? 'Save' : 'Update';

  // Save / Update action
  savePopup.onclick = async () => {
  const formData = new FormData(popupForm);
  const data = Object.fromEntries(formData.entries());

  const endpoint =
    type === "admin"
      ? mode === "add"
        ? "/add_admin"
        : "/modify_admin"
      : mode === "add"
      ? "/add_fleet"
      : "/modify_fleet";

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    const result = await response.json();

    if (result.success) {
      mockAction(result.message);
      popupModal.classList.add("hidden");
      setTimeout(() => location.reload(), 1000);
    } else {
      mockAction(`Error: ${result.message}`);
    }
  } catch (err) {
    console.error(err);
    mockAction("Failed to connect to the server.");
  }
};

}

cancelPopup.onclick = () => popupModal.classList.add('hidden');

// Attach Add buttons
document.querySelectorAll('button').forEach((btn) => {
  if (btn.textContent.includes('Add New Admin')) {
    btn.setAttribute('onclick', "openPopup('admin', 'add')");
  }
  if (btn.textContent.includes('Add New Aircraft')) {
    btn.setAttribute('onclick', "openPopup('fleet', 'add')");
  }
});

// Attach Modify buttons (detect table row data)
document.querySelectorAll('.text-blue-600').forEach((btn) => {
  btn.addEventListener('click', () => {
    const row = btn.closest('tr');
    const cells = row.querySelectorAll('td');

    if (row.closest('#admins-table')) {
      openPopup('admin', 'modify', {
        EID: cells[0]?.textContent.trim(),
        Name: cells[1]?.textContent.trim(),
        Email: cells[2]?.textContent.trim(),
      });
    } else if (row.closest('#fleet-table')) {
      openPopup('fleet', 'modify', {
        c_code: cells[0]?.textContent.trim(),
        c_name: cells[1]?.textContent.trim(),
        c_email: cells[2]?.textContent.trim(),
        flight_type: cells[3]?.textContent.trim(),
        flight_model: cells[4]?.textContent.trim(),
        flight_no: cells[5]?.textContent.trim(),
      });
    }
  });
});

// === DELETE HANDLER ===
document.querySelectorAll(".text-red-600").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const row = btn.closest("tr");
    const cells = row.querySelectorAll("td");

    let endpoint, payload, confirmMsg;

    if (row.closest("#admins-table")) {
      const EID = cells[0]?.textContent.trim();
      endpoint = "/delete_admin";
      payload = { EID };
      confirmMsg = `Are you sure you want to delete Admin ID: ${EID}?`;
    } else if (row.closest("#fleet-table")) {
      const c_code = cells[0]?.textContent.trim();
      endpoint = "/delete_fleet";
      payload = { c_code };
      confirmMsg = `Are you sure you want to delete Fleet Code: ${c_code}?`;
    } else {
      return;
    }

    if (!confirm(confirmMsg)) return;

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const result = await response.json();

      if (result.success) {
        mockAction(result.message);
        setTimeout(() => location.reload(), 1000);
      } else {
        mockAction(`Error: ${result.message}`);
      }
    } catch (err) {
      console.error(err);
      mockAction("Failed to delete. Server error.");
    }
  });
});

const sidebar = document.querySelector("aside");
const sidebarToggle = document.getElementById("sidebar-toggle");
const overlay = document.createElement("div");
overlay.className = "sidebar-overlay";
document.body.appendChild(overlay);

sidebarToggle?.addEventListener("click", () => {
  sidebar.classList.toggle("open");
  overlay.classList.toggle("active");
});

overlay.addEventListener("click", () => {
  sidebar.classList.remove("open");
  overlay.classList.remove("active");
  document.querySelector("main, header, .flex-grow")?.classList.remove("content-blur");
});



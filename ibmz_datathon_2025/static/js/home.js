    document.addEventListener('DOMContentLoaded', function() {

        const flowDescriptions = {
            step1: {
                title: '1. Data Synthesis',
                content: 'The system ingests a vast array of real-time and static data. This includes public datasets from aviation authorities like the FAA, open data sources such as OurAirports for facility information, combined with live weather feeds and detailed terrain data from Digital Elevation Models.'
            },
            step2: {
                title: '2. Risk Analysis',
                content: 'Our core algorithm utilizes geospatial analysis and optimization techniques to calculate the optimal glide path. A machine learning model then ranks all feasible landing sites based on a multi-variable risk assessment that considers factors like runway length, crosswind component, and terrain.'
            },
            step3: {
                title: '3. Pilot Interface',
                content: 'The final output is a prioritized list of the safest landing options, presented on an intuitive dashboard. This provides pilots with an objective, data-backed recommendation, enabling them to make the most optimal decision in a matter of seconds.'
            }
        };

        const flowSteps = document.querySelectorAll('.flow-step');
        const descTitle = document.getElementById('descTitle');
        const descContent = document.getElementById('descContent');

        flowSteps.forEach(step => {
            step.addEventListener('click', () => {
                flowSteps.forEach(s => s.classList.remove('active'));
                step.classList.add('active');
                const stepData = flowDescriptions[step.id];
                descTitle.textContent = stepData.title;
                descContent.textContent = stepData.content;
            });
        });

        let currentProcessState = 'manual';
        const toggleBtn = document.getElementById('toggleProcessBtn');
        const manualProcessDiv = document.getElementById('manualProcess');
        const aeroNavProcessDiv = document.getElementById('aeroNavProcess');
        
        aeroNavProcessDiv.style.display = 'none';

        toggleBtn.addEventListener('click', () => {
            if (currentProcessState === 'manual') {
                manualProcessDiv.style.display = 'none';
                aeroNavProcessDiv.style.display = 'block';
                toggleBtn.textContent = 'Show Manual Process';
                currentProcessState = 'aeroNav';
            } else {
                manualProcessDiv.style.display = 'block';
                aeroNavProcessDiv.style.display = 'none';
                toggleBtn.textContent = 'See the VyomRaksha AI Difference';
                currentProcessState = 'manual';
            }
        });
        
        const chartCtx = document.getElementById('dataSourcesChart').getContext('2d');
        const dataListItems = document.querySelectorAll('#dataList .data-item');
        const chartData = {
            labels: ['Airport & Facility Data', 'Historical & Safety Data', 'Geospatial & Terrain Data', 'Real-time Weather Data'],
            datasets: [{
                label: 'Data Sources',
                data: [25, 25, 25, 25],
                backgroundColor: [
                    'rgba(15, 118, 110, 0.7)',
                    'rgba(5, 150, 105, 0.7)',
                    'rgba(16, 185, 129, 0.7)',
                    'rgba(110, 231, 183, 0.7)'
                ],
                borderColor: [
                    '#0d9488',
                    '#059669',
                    '#10b981',
                    '#6ee7b7'
                ],
                borderWidth: 1,
                hoverOffset: 4
            }]
        };

        const dataSourcesChart = new Chart(chartCtx, {
            type: 'doughnut',
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            color: '#4b5563',
                            font: {
                                size: 12
                            },
                            boxWidth: 20,
                            padding: 20
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return ` ${context.label}`;
                            }
                        }
                    }
                },
                onClick: (event, elements) => {
                    if (elements.length > 0) {
                        const activeElement = elements[0];
                        const label = dataSourcesChart.data.labels[activeElement.index];
                        
                        dataListItems.forEach(item => {
                            if (item.dataset.category === label) {
                                item.classList.remove('hidden');
                            } else {
                                item.classList.add('hidden');
                            }
                        });
                    } else {
                        dataListItems.forEach(item => item.classList.remove('hidden'));
                    }
                }
            }
        });
        
        const navLinks = document.querySelectorAll('.nav-link');
        const sections = document.querySelectorAll('main section');
        
        const observerOptions = {
            root: null,
            rootMargin: '0px',
            threshold: 0.4
        };

        const sectionObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    navLinks.forEach(link => {
                        link.classList.remove('active');
                        if (link.getAttribute('href').substring(1) === entry.target.id) {
                            link.classList.add('active');
                        }
                    });
                }
            });
        }, observerOptions);

        sections.forEach(section => {
            sectionObserver.observe(section);
        });

        /* CHATBOT TOGGLE LOGIC */
        const chatbotIcon = document.getElementById('chatbot-icon');
        const chatWindow = document.getElementById('chat-window');
        const closeChatBtn = document.getElementById('close-chat-btn');

        chatbotIcon.addEventListener('click', () => {
            chatWindow.classList.toggle('open');
            if (chatWindow.classList.contains('open')) {
                document.getElementById('chat-input').focus();
            }
        });

        closeChatBtn.addEventListener('click', () => {
            chatWindow.classList.remove('open');
        });
        /* END CHATBOT TOGGLE LOGIC */

        /* GEMINI API CORE CONFIG */
        const MAX_RETRIES = 5;
        const API_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key=';
        const API_KEY = window.API_KEY; // IMPORTANT: ADD YOUR API KEY HERE
        
        async function geminiApiCall(userQuery, systemPrompt, retries = 0) {
            if (!API_KEY) {
                return "Error: API_KEY is missing. Please add your Google AI Studio API key to the script.";
            }

            if (retries >= MAX_RETRIES) {
                return "Error: Maximum API retry limit reached.";
            }

            const payload = {
                contents: [{ parts: [{ text: userQuery }] }],
                systemInstruction: { parts: [{ text: systemPrompt }] },
            };

            try {
                const response = await fetch(API_URL + API_KEY, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) {
                    if (response.status === 429 || response.status >= 500) {
                        const delay = Math.pow(2, retries) * 1000;
                        await new Promise(resolve => setTimeout(resolve, delay));
                        return geminiApiCall(userQuery, systemPrompt, retries + 1);
                    }
                    const errorBody = await response.json();
                    console.error("API Error Response:", errorBody);
                    throw new Error(`API request failed with status ${response.status}: ${errorBody.error.message}`);
                }

                const result = await response.json();
                const text = result.candidates?.[0]?.content?.parts?.[0]?.text;
                
                if (!text) {
                     return "Sorry, I received an empty response. Could you please try rephrasing?";
                }
                return text;

            } catch (error) {
                console.error("Gemini API Error:", error);
                return `Error: ${error.message}. Check the console for more details.`;
            }
        }
        /* END GEMINI API CORE CONFIG */

        /* LLM Feature 1: Emergency Protocol Generator (in Challenge Section) */
        const scenarioInput = document.getElementById('scenarioInput');
        const generateChecklistBtn = document.getElementById('generateChecklistBtn');
        const checklistOutput = document.getElementById('checklistOutput');
        const loadingIndicator = document.getElementById('loadingIndicator');

        generateChecklistBtn.addEventListener('click', async () => {
            const scenario = scenarioInput.value.trim();
            if (!scenario) {
                checklistOutput.innerHTML = '<p class="text-red-500 text-sm">Please enter a scenario first, like "Engine fire at cruise altitude".</p>';
                return;
            }

            loadingIndicator.classList.remove('hidden');
            checklistOutput.innerHTML = '';
            
            const systemPrompt = `You are an expert aviation safety instructor and former pilot. The user is simulating an in-flight emergency. Provide a concise, prioritized 4-step checklist of IMMEDIATE pilot actions for the following scenario. Your response MUST focus ONLY on the critical first steps to stabilize the aircraft (e.g., maintain control, identify problem) before relying on automated systems. Format the response as a numbered markdown list (1., 2., 3., 4.). DO NOT include any introductory or concluding text.`;
            
            const userQuery = `Emergency Scenario: ${scenario}`;

            const generatedText = await geminiApiCall(userQuery, systemPrompt);

            loadingIndicator.classList.add('hidden');
            
            const htmlOutput = generatedText.split('\n')
                .filter(line => line.match(/^\s*\d+\. /))
                .map(line => {
                    const step = line.substring(line.indexOf('.') + 1).trim();
                    return `<li class="list-none flex items-start"><span class="text-teal-600 font-bold mr-2">&#9679;</span>${step}</li>`;
                })
                .join('');

            if (htmlOutput) {
                checklistOutput.innerHTML = `<ul class="space-y-1 text-base">${htmlOutput}</ul>`;
            } else {
                checklistOutput.innerHTML = `<p>${generatedText}</p>`;
            }
        });
        /* END LLM Feature 1 */

        /* LLM Feature 2: Chatbot (in Floating Container) */
        const chatInput = document.getElementById('chat-input');
        const chatSendBtn = document.getElementById('chat-send-btn');
        const chatMessages = document.getElementById('chat-messages');

        const chatContext = "The user is exploring an interactive report for a project named 'VyomRaksha AI', which is an AI-powered decision support system for pilots during in-flight emergencies. Its core goals are to reduce cognitive load, provide objective, data-backed landing options, and synthesize real-time and static data (weather, terrain, airport info, historical incidents). Answer questions strictly based on this context and the information visible in the report sections (Problem, Solution, Data Core, Impact). Do not invent outside aviation facts.";
        
        function appendMessage(sender, text) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `p-2 max-w-[85%] text-sm ${sender === 'user' ? 'message-user ml-auto' : 'message-ai mr-auto'}`;
            messageDiv.textContent = text;
            chatMessages.appendChild(messageDiv);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        async function handleChatSend() {
            const userText = chatInput.value.trim();
            if (!userText) return;

            chatInput.value = '';
            appendMessage('user', userText);

            chatInput.disabled = true;
            chatSendBtn.disabled = true;
            chatSendBtn.innerHTML = '...'; 

            const aiResponse = await geminiApiCall(userText, chatContext);
            
            appendMessage('ai', aiResponse);

            chatInput.disabled = false;
            chatSendBtn.disabled = false;
            chatSendBtn.innerHTML = '&#x27A4;';
            chatInput.focus();
        }

        chatSendBtn.addEventListener('click', handleChatSend);
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                handleChatSend();
            }
        });
        /* END LLM Feature 2 */
    });
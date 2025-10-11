const scenarioInput = document.getElementById('scenario-input');
    const generateScenarioBtn = document.getElementById('generate-scenario-btn');
    const complexityLevel = document.getElementById('complexity-level');
    const generateChecklistBtn = document.getElementById('generate-checklist-btn');
    const checklistResult = document.getElementById('checklist-result');
    const loaderChecklist = document.getElementById('loader-checklist');
    const errorChecklist = document.getElementById('error-message-checklist');
    const placeholder = document.getElementById('placeholder');
    const debriefBtn = document.getElementById('debrief-btn');
    const debriefColumn = document.getElementById('debrief-column');
    const loaderDebrief = document.getElementById('loader-debrief');
    const debriefResult = document.getElementById('debrief-result');
    const errorDebrief = document.getElementById('error-message-debrief');
    const placeholderDebrief = document.getElementById('placeholder-debrief');

    let currentScenario = '';
    let currentChecklist = '';

    generateScenarioBtn.addEventListener('click', () =>
      generateScenario(complexityLevel.value)
    );
    generateChecklistBtn.addEventListener('click', () => {
      const scenario = scenarioInput.value.trim();
      if (!scenario) {
        displayError(
          'Please enter an emergency scenario.',
          errorChecklist,
          loaderChecklist,
          placeholder,
          checklistResult
        );
        return;
      }
      currentScenario = scenario;
      generateChecklist(scenario);
    });
    debriefBtn.addEventListener('click', () =>
      debriefScenario(currentScenario, currentChecklist)
    );

    async function generateScenario(complexity) {
      scenarioInput.placeholder = 'Generating a scenario...';
      generateScenarioBtn.disabled = true;

      const systemPrompt =
        'You are an expert aviation training simulator. Generate a realistic in-flight emergency scenario.';
      const userQuery = `Generate a "${complexity}" scenario.`;

      try {
        const text = await callGeminiAPI(systemPrompt, userQuery);
        scenarioInput.value = text;
      } catch (err) {
        scenarioInput.value = `Error: Could not generate scenario. ${err.message}`;
      } finally {
        scenarioInput.placeholder =
          'e.g., Engine fire on aircraft A320 during cruise at FL350.';
        generateScenarioBtn.disabled = false;
      }
    }

    async function generateChecklist(scenario) {
      showLoading(true, loaderChecklist, placeholder, checklistResult, errorChecklist);
      debriefBtn.classList.add('hidden');
      debriefColumn.classList.add('hidden');
      generateChecklistBtn.disabled = true;

      const systemPrompt =
        'You are VyomRaksha, an aviation AI assistant. Generate immediate prioritized emergency checklist steps.';
      const userQuery = `Scenario: ${scenario}`;

      try {
        const text = await callGeminiAPI(systemPrompt, userQuery);
        currentChecklist = text;
        displayChecklist(text);
        debriefBtn.classList.remove('hidden');
      } catch (err) {
        displayError(`Checklist Error: ${err.message}`, errorChecklist, loaderChecklist, placeholder, checklistResult);
      } finally {
        generateChecklistBtn.disabled = false;
      }
    }

    async function debriefScenario(scenario, checklist) {
      debriefColumn.classList.remove('hidden');
      showLoading(true, loaderDebrief, placeholderDebrief, debriefResult, errorDebrief);
      debriefBtn.disabled = true;

      const systemPrompt =
        'You are a flight analyst. Provide a concise debriefing explaining key risks, logic of actions, and next steps.';
      const userQuery = `Scenario: "${scenario}"\nChecklist:\n"${checklist}"`;

      try {
        const text = await callGeminiAPI(systemPrompt, userQuery);
        displayDebrief(text);
      } catch (err) {
        displayError(`Debrief Error: ${err.message}`, errorDebrief, loaderDebrief, placeholderDebrief, debriefResult);
      } finally {
        debriefBtn.disabled = false;
      }
    }

    async function callGeminiAPI(systemPrompt, userQuery) {
      const apiKey = "AIzaSyCawCBx7WWrO8bdl1R0W-y8CC3Vpbz8e3U"; // Insert your Gemini API key here
      if (!apiKey) throw new Error("Missing API key. Please add it in callGeminiAPI().");

      const apiUrl = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key=${apiKey}`;
      const payload = {
        contents: [{ parts: [{ text: userQuery }] }],
        systemInstruction: { parts: [{ text: systemPrompt }] },
      };

      const res = await fetch(apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const data = await res.json();
      const text = data?.candidates?.[0]?.content?.parts?.[0]?.text;
      if (!text) throw new Error('Empty response from API');
      return text;
    }

    function showLoading(isLoading, loader, placeholder, result, error) {
      placeholder?.classList.add('hidden');
      result?.classList.add('hidden');
      error?.classList.add('hidden');
      loader?.classList.toggle('hidden', !isLoading);
    }

    function displayError(msg, error, loader, placeholder, result) {
      showLoading(false, loader, placeholder, result, error);
      error.textContent = msg;
      error.classList.remove('hidden');
    }

    function displayChecklist(text) {
      showLoading(false, loaderChecklist, placeholder, checklistResult, errorChecklist);
      checklistResult.innerHTML = formatChecklist(text);
      checklistResult.classList.remove('hidden');
    }

    function displayDebrief(text) {
      showLoading(false, loaderDebrief, placeholderDebrief, debriefResult, errorDebrief);
      debriefResult.innerHTML = text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br><br>');
      debriefResult.classList.remove('hidden');
    }

    function formatChecklist(text) {
      const lines = text.trim().split('\n');
      let html = '';
      let inList = false;
      for (let line of lines) {
        line = line.trim();
        if (!line) continue;
        if (/^\d+\./.test(line)) {
          if (!inList) {
            html +=
              '<ol class="list-decimal list-inside space-y-3 text-gray-800 text-left w-full">';
            inList = true;
          }
          const item = sanitizeHTML(line.substring(line.indexOf('.') + 1).trim());
          html += `<li class="pl-2">${item}</li>`;
        } else {
          if (inList) {
            html += '</ol>';
            inList = false;
          }
          const header = sanitizeHTML(line.replace(':', '').trim());
          html += `<h3 class="text-xl font-bold text-teal-700 mt-4 mb-3 text-left w-full">${header}</h3>`;
        }
      }
      if (inList) html += '</ol>';
      return html;
    }

    function sanitizeHTML(str) {
      return str.replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
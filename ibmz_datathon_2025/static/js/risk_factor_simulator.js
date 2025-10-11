 // --- DOM Elements ---
        const runwayWeightSlider = document.getElementById('runway-weight');
        const crosswindWeightSlider = document.getElementById('crosswind-weight');
        const terrainWeightSlider = document.getElementById('terrain-weight');
        const weatherWeightSlider = document.getElementById('weather-weight');

        const runwayWeightValue = document.getElementById('runway-weight-value');
        const crosswindWeightValue = document.getElementById('crosswind-weight-value');
        const terrainWeightValue = document.getElementById('terrain-weight-value');
        const weatherWeightValue = document.getElementById('weather-weight-value');

        const scoreCard = document.getElementById('score-card');
        const safetyScoreDisplay = document.getElementById('safety-score');
        const scoreDescriptionDisplay = document.getElementById('score-description');

        // --- Fixed Scenario Conditions (0.0 to 1.0) ---
        // These represent a single, unchanging emergency situation.
        const SCENARIO_CONDITIONS = {
            runway: 0.9,    // A long runway is available (Good)
            crosswind: 0.6, // Moderate crosswind (Challenging)
            terrain: 0.8,   // Mostly flat terrain (Good)
            weather: 0.7    // Decent visibility (Fair)
        };

        // --- Calculation and UI Update Logic ---
        function calculateSafetyScore() {
            // Get current weight values from sliders
            const weights = {
                runway: parseInt(runwayWeightSlider.value),
                crosswind: parseInt(crosswindWeightSlider.value),
                terrain: parseInt(terrainWeightSlider.value),
                weather: parseInt(weatherWeightSlider.value)
            };

            // Calculate the total weight to normalize the values
            const totalWeight = weights.runway + weights.crosswind + weights.terrain + weights.weather;

            // Calculate the weighted score for each factor
            // For negative factors like crosswind, a higher condition value is worse, so we invert its contribution (1 - condition).
            const runwayScore = (weights.runway / totalWeight) * SCENARIO_CONDITIONS.runway;
            const crosswindScore = (weights.crosswind / totalWeight) * (1 - SCENARIO_CONDITIONS.crosswind);
            const terrainScore = (weights.terrain / totalWeight) * SCENARIO_CONDITIONS.terrain;
            const weatherScore = (weights.weather / totalWeight) * SCENARIO_CONDITIONS.weather;

            // The final score is the sum of the weighted scores, scaled to 100
            const finalScore = Math.round((runwayScore + crosswindScore + terrainScore + weatherScore) * 100);

            updateUI(finalScore, weights);
        }

        function updateUI(score, weights) {
            // Update slider value displays
            runwayWeightValue.textContent = `${weights.runway}%`;
            crosswindWeightValue.textContent = `${weights.crosswind}%`;
            terrainWeightValue.textContent = `${weights.terrain}%`;
            weatherWeightValue.textContent = `${weights.weather}%`;
            
            // Update the main score display
            safetyScoreDisplay.textContent = score;

            // Update score description and color based on the score
            scoreCard.classList.remove('bg-green-100', 'border-green-300', 'bg-yellow-100', 'border-yellow-300', 'bg-red-100', 'border-red-300');
            safetyScoreDisplay.classList.remove('text-green-600', 'text-yellow-600', 'text-red-600');
            
            if (score >= 80) {
                scoreDescriptionDisplay.textContent = 'Optimal';
                scoreCard.classList.add('bg-green-100', 'border-green-300');
                safetyScoreDisplay.classList.add('text-green-600');
            } else if (score >= 60) {
                scoreDescriptionDisplay.textContent = 'Acceptable';
                scoreCard.classList.add('bg-yellow-100', 'border-yellow-300');
                safetyScoreDisplay.classList.add('text-yellow-600');
            } else {
                scoreDescriptionDisplay.textContent = 'Marginal';
                scoreCard.classList.add('bg-red-100', 'border-red-300');
                safetyScoreDisplay.classList.add('text-red-600');
            }
        }

        // --- Event Listeners ---
        const sliders = [runwayWeightSlider, crosswindWeightSlider, terrainWeightSlider, weatherWeightSlider];
        sliders.forEach(slider => {
            slider.addEventListener('input', calculateSafetyScore);
        });

        // --- Initial Calculation on Load ---
        window.addEventListener('load', calculateSafetyScore);
document.addEventListener('DOMContentLoaded', () => {
    initSimulation();
});

async function initSimulation() {
    const loadingScreen = document.getElementById('loading-screen');
    const mainInterface = document.getElementById('main-interface');
    
    try {
        const response = await fetch('/api/new_scenario', { method: 'POST' });
        const data = await response.json();
        
        if (data.error) throw new Error(data.error);
        
        renderScenario(data);
        
        // Simulate boot sequence
        setTimeout(() => {
            loadingScreen.classList.add('hidden');
            mainInterface.classList.remove('hidden');
        }, 1500);
        
    } catch (error) {
        console.error('Simulation Init Failed:', error);
        alert('Failed to initialize simulation. Please refresh.');
    }
}

function renderScenario(data) {
    // Environment
    document.getElementById('env-temp').textContent = data.environment.temp;
    document.getElementById('env-humidity').textContent = data.environment.humidity;
    document.getElementById('env-soil').textContent = data.environment.soil_moisture;
    document.getElementById('env-weather').textContent = data.environment.weather_forecast;
    
    // Crop
    document.getElementById('crop-name').textContent = data.crop.name;
    document.getElementById('crop-stage').textContent = data.crop.stage;
    document.getElementById('crop-health-val').textContent = data.crop.health;
    
    // Parse health percentage for bar width
    const healthMatch = data.crop.health.match(/(\d+)%/);
    if (healthMatch) {
        document.getElementById('crop-health-bar').style.width = `${healthMatch[1]}%`;
    }
    
    // Crisis
    document.getElementById('crisis-title').textContent = data.crisis.title;
    document.getElementById('crisis-desc').textContent = data.crisis.description;
    
    // Options
    const optionsContainer = document.getElementById('options-container');
    optionsContainer.innerHTML = '';
    
    data.options.forEach(opt => {
        const btn = document.createElement('button');
        btn.className = 'option-btn w-full text-left p-4 rounded border border-gray-700 bg-gray-800 hover:bg-gray-700 hover:border-agri-green transition-colors group';
        btn.onclick = () => makeDecision(opt.id);
        
        btn.innerHTML = `
            <div class="flex items-center gap-3">
                <div class="font-mono text-agri-green font-bold text-lg group-hover:text-white">OPT_${opt.id}</div>
                <div class="text-sm text-gray-300 group-hover:text-white">${opt.text}</div>
            </div>
        `;
        optionsContainer.appendChild(btn);
    });
}

async function makeDecision(decisionId) {
    // Disable buttons
    const buttons = document.querySelectorAll('.option-btn');
    buttons.forEach(btn => btn.disabled = true);
    
    // Show processing state
    const optionsContainer = document.getElementById('options-container');
    optionsContainer.classList.add('opacity-50', 'pointer-events-none');
    
    try {
        const response = await fetch('/api/evaluate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ decision_id: decisionId })
        });
        
        const result = await response.json();
        renderResult(result);
        
    } catch (error) {
        console.error('Evaluation Failed:', error);
        alert('Decision evaluation failed.');
    }
}

function renderResult(result) {
    const terminal = document.getElementById('result-terminal');
    const decisionPanel = document.getElementById('decision-panel');
    
    decisionPanel.classList.add('hidden');
    terminal.classList.remove('hidden');
    
    document.getElementById('result-score').textContent = result.score;
    document.getElementById('result-title').textContent = result.outcome_title;
    
    // Typewriter effect for analysis
    const analysisEl = document.getElementById('result-analysis');
    analysisEl.textContent = '';
    let i = 0;
    const text = result.analysis;
    const typeWriter = setInterval(() => {
        if (i < text.length) {
            analysisEl.textContent += text.charAt(i);
            i++;
        } else {
            clearInterval(typeWriter);
        }
    }, 20);
    
    // Metrics
    const metricsContainer = document.getElementById('result-metrics');
    metricsContainer.innerHTML = '';
    
    for (const [key, value] of Object.entries(result.metrics_change)) {
        const div = document.createElement('div');
        div.className = 'bg-gray-800 p-2 rounded text-center';
        div.innerHTML = `
            <div class="text-gray-500 uppercase text-[10px] mb-1">${key.replace('_', ' ')}</div>
            <div class="font-mono font-bold ${value.includes('+') ? 'text-agri-green' : 'text-red-400'}">${value}</div>
        `;
        metricsContainer.appendChild(div);
    }
}
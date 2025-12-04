import os
import json
import random
from flask import Flask, render_template, request, jsonify, session
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

# Initialize OpenAI client
try:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
except Exception as e:
    client = None
    print(f"OpenAI Client Init Error: {e}")

# Mock data for fallback
CROPS = ["小麦", "玉米", "水稻", "大豆", "番茄", "草莓"]
STAGES = ["播种期", "幼苗期", "开花期", "结果期", "成熟期"]

MOCK_SCENARIO = {
    "environment": {"temp": "38°C", "humidity": "35%", "soil_moisture": "12%", "weather_forecast": "持续高温预警"},
    "crop": {"name": "玉米", "stage": "抽穗期", "health": "65% (热胁迫)"},
    "crisis": {"title": "极端高温热害", "description": "连续3天温度超过35°C，花粉活力急剧下降，若不干预预计减产40%。"},
    "options": [
        {"id": "A", "text": "启动紧急喷灌降温 (成本: $500, 效果: 显著)"},
        {"id": "B", "text": "喷洒抗逆调节剂 (成本: $200, 效果: 中等)"},
        {"id": "C", "text": "放弃干预，保存资金 (成本: $0, 风险: 极高)"}
    ]
}

MOCK_EVALUATION = {
    "score": 88,
    "outcome_title": "危机缓解，产量保全",
    "analysis": "【演示模式】你的决策非常及时。紧急喷灌虽然增加了短期成本，但成功将冠层温度降低了5°C，保住了关键的授粉期。预计最终产量仅受轻微影响。",
    "metrics_change": {
        "yield_projection": "+25%",
        "budget": "-$500",
        "sustainability": "+10"
    }
}

def get_ai_response(system_prompt, user_prompt, is_scenario=True):
    if not client or not os.getenv("OPENAI_API_KEY") or "sk-your" in os.getenv("OPENAI_API_KEY", ""):
        print("Using Mock Data (No valid API Key)")
        return MOCK_SCENARIO if is_scenario else MOCK_EVALUATION

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.7
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"OpenAI API Error: {e}")
        return MOCK_SCENARIO if is_scenario else MOCK_EVALUATION

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/api/new_scenario', methods=['POST'])
def new_scenario():
    """Generates a new agricultural crisis scenario."""
    crop = random.choice(CROPS)
    stage = random.choice(STAGES)
    
    system_prompt = """
    你是一个专业的农业模拟引擎。请生成一个农业决策模拟场景。
    输出必须是严格的 JSON 格式。
    场景应该包含：
    1. 环境数据 (温度, 湿度, 土壤pH, 降水概率)
    2. 作物状态 (健康度, 生长阶段)
    3. 突发危机 (例如：突发干旱, 蝗虫灾害, 氮肥过量, 市场价格暴跌)
    4. 3个可能的决策选项 (每个选项都有不同的成本和潜在风险)
    
    JSON 结构示例:
    {
        "environment": {"temp": "35°C", "humidity": "40%", "soil_moisture": "15%", "weather_forecast": "未来7天无雨"},
        "crop": {"name": "玉米", "stage": "抽穗期", "health": "75% (轻度缺水)"},
        "crisis": {"title": "高温热害预警", "description": "持续高温导致花粉活力下降，预计减产风险高。"},
        "options": [
            {"id": "A", "text": "全功率开启滴灌系统 (成本: 高, 效果: 快)"},
            {"id": "B", "text": "喷洒叶面肥和抗蒸腾剂 (成本: 中, 效果: 中)"},
            {"id": "C", "text": "维持现状，等待自然降雨 (成本: 0, 风险: 极高)"}
        ]
    }
    """
    
    user_prompt = f"生成一个关于 {crop} 在 {stage} 的复杂农业场景。"
    
    scenario = get_ai_response(system_prompt, user_prompt, is_scenario=True)
    
    # Ensure session is populated even with mock data
    session['current_scenario'] = scenario
    return jsonify(scenario)

@app.route('/api/evaluate', methods=['POST'])
def evaluate_decision():
    """Evaluates the user's decision based on the current scenario."""
    data = request.json
    decision_id = data.get('decision_id')
    scenario = session.get('current_scenario')
    
    if not scenario:
        return jsonify({"error": "No active scenario"}), 400
        
    selected_option = next((opt for opt in scenario['options'] if opt['id'] == decision_id), None)
    
    system_prompt = """
    你是一个农业专家评分系统。根据用户的决策和当前场景，推演后果。
    输出必须是严格的 JSON 格式。
    
    JSON 结构示例:
    {
        "score": 85,
        "outcome_title": "危机解除，但成本超支",
        "analysis": "你的决策有效缓解了热害，保住了大部分产量。但是全功率灌溉导致水电成本激增，且土壤出现轻微板结风险。",
        "metrics_change": {
            "yield_projection": "+15%",
            "budget": "-$2000",
            "sustainability": "-5"
        }
    }
    """
    
    user_prompt = f"""
    场景: {json.dumps(scenario)}
    用户选择: {selected_option['text']}
    
    请评估这个决策的短期和长期影响。
    """
    
    result = get_ai_response(system_prompt, user_prompt, is_scenario=False)
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
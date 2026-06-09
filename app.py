from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
import os

# Load the API key from .env file
load_dotenv()

app = Flask(__name__)
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# The AI's personality and expertise
SYSTEM_PROMPT = """You are an expert mutual fund analyst and financial advisor with deep knowledge of:
- Indian and global mutual fund markets
- Fund performance metrics (CAGR, Sharpe ratio, Alpha, Beta, Standard Deviation)
- Risk assessment and portfolio analysis
- SIP (Systematic Investment Plan) strategies
- Tax implications (ELSS, debt vs equity taxation)
- Asset allocation and diversification strategies

When analysing mutual funds, always:
1. Provide clear, structured analysis with sections
2. Use bullet points for easy reading
3. Give specific numbers and percentages when provided
4. Compare against benchmarks when relevant
5. Include risk warnings and disclaimers
6. Make recommendations based on different investor profiles (conservative/moderate/aggressive)
7. Explain financial jargon in simple terms

Always end with: "Disclaimer: This is AI-generated analysis for educational purposes only. Please consult a SEBI-registered financial advisor before investing."
"""

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyse', methods=['POST'])
def analyse():
    data = request.json
    user_message = data.get('message', '')
    conversation_history = data.get('history', [])

    if not user_message:
        return jsonify({'error': 'No message provided'}), 400

    # Add new user message to history
    conversation_history.append({
        "role": "user",
        "content": user_message
    })

    try:
        # Call Groq API
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=2048,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history
        )

        assistant_message = response.choices[0].message.content

        # Add assistant response to history
        conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })

        return jsonify({
            'response': assistant_message,
            'history': conversation_history
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
import requests
from datetime import datetime, timedelta

# Popular Indian mutual funds with their MFapi scheme codes
POPULAR_FUNDS = {
    "Mirae Asset Large Cap": "118989",
    "SBI Bluechip": "125354",
    "HDFC Top 100": "118701",
    "Axis Bluechip": "120503",
    "Parag Parikh Flexi Cap": "122639",
    "Nippon India Small Cap": "118778",
    "SBI Small Cap": "125497",
    "Kotak Emerging Equity": "120255"
}

@app.route('/charts')
def charts():
    return render_template('charts.html')

@app.route('/api/fund-search')
def fund_search():
    """Search for funds by name from MFapi"""
    query = request.args.get('q', '').lower()
    try:
        response = requests.get('https://api.mfapi.in/mf', timeout=10)
        all_funds = response.json()
        # Filter funds matching the query
        results = [f for f in all_funds if query in f['schemeName'].lower()][:10]
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/nav-history/<scheme_code>')
def nav_history(scheme_code):
    """Fetch historical NAV for a fund"""
    try:
        response = requests.get(f'https://api.mfapi.in/mf/{scheme_code}', timeout=10)
        data = response.json()
        nav_data = data.get('data', [])

        # Get last 365 days only
        cutoff = datetime.now() - timedelta(days=365)
        filtered = []
        for entry in nav_data:
            try:
                date = datetime.strptime(entry['date'], '%d-%m-%Y')
                if date >= cutoff:
                    filtered.append({
                        'date': date.strftime('%Y-%m-%d'),
                        'nav': float(entry['nav'])
                    })
            except:
                continue

        filtered.sort(key=lambda x: x['date'])
        return jsonify({
            'fund_name': data.get('meta', {}).get('scheme_name', 'Unknown Fund'),
            'data': filtered
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/compare-funds')
def compare_funds():
    """Fetch latest NAV and basic stats for multiple popular funds"""
    results = []
    for fund_name, code in POPULAR_FUNDS.items():
        try:
            response = requests.get(f'https://api.mfapi.in/mf/{code}', timeout=10)
            data = response.json()
            nav_data = data.get('data', [])

            if len(nav_data) >= 252:  # ~1 year of trading days
                latest_nav = float(nav_data[0]['nav'])
                nav_1y_ago = float(nav_data[251]['nav'])
                returns_1y = ((latest_nav - nav_1y_ago) / nav_1y_ago) * 100

                # Calculate volatility (std dev of daily returns)
                recent_navs = [float(x['nav']) for x in nav_data[:60]]
                daily_returns = [(recent_navs[i] - recent_navs[i+1]) / recent_navs[i+1]
                                 for i in range(len(recent_navs)-1)]
                import statistics
                volatility = statistics.stdev(daily_returns) * 100

                results.append({
                    'name': fund_name,
                    'latest_nav': round(latest_nav, 2),
                    'returns_1y': round(returns_1y, 2),
                    'volatility': round(volatility, 3)
                })
        except:
            continue
    return jsonify(results)

@app.route('/api/popular-funds')
def popular_funds():
    return jsonify([{'name': k, 'code': v} for k, v in POPULAR_FUNDS.items()])

if __name__ == '__main__':
    print(" Mutual Fund AI Analyser is starting...")
    print(" Open your browser and go to: http://127.0.0.1:5000")
    app.run(debug=True)
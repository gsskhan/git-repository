Step 1: Create project
        mkdir demo-mcp-py
        cd demo-mcp-py
        python -m venv .venv
        source .venv/bin/activate
        pip install mcp openai python-dotenv

Step 2: create .env file in root of project with following contents.

        GROQ_API_KEY=<your groq api key>
        GROQ_MODEL=openai/gpt-oss-20b

        Note: GROQ_API_KEY value should be your API key.

Step 3: Run client.

        (.venv) $ python src/client.py 
        ✅ Logged $14.50 for coffee under **food**.

        📊 **Spending Summary**

        | Category | Total Spent |
        |----------|-------------|
        | food     | $14.50 |

        **Grand Total:** $14.50

        Let me know if you'd like to add more expenses or see a detailed list!
        (.venv) $ 
# Step 1: Import Flask
from flask import Flask

# Step 2: Create our RetailIQ application
app = Flask(__name__)


# Step 3: Create the home page
@app.route("/")
def home():

    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>RetailIQ</title>
    </head>

    <body>
        <h1>Welcome to RetailIQ!</h1>

        <h2>AI-Powered Retail Intelligence Platform</h2>

        <p>Our smart retail platform is under development.</p>

        <p>Building intelligent retail solutions!</p>
    </body>
    </html>
    """


# Step 4: Start our application
if __name__ == "__main__":
    app.run(debug=True)
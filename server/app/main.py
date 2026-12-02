from fastapi import FastAPI

app = FastAPI(title="Revision Intelligence")

@app.get("/")
def home():
    return {"message:" : "Hello from the server"}

@app.get("/users")
def users():
    return [
        {"Yash": "Software Engineer"},
        {"Jason": "GTA 6 Protagonist"},
        {"Dr Doom": "Main villian of Avengers Doomsday"},
        {"Peely": "He's from Fortnite"}
    ]
from fastapi import FastAPI

print("MAIN FILE LOADED ✅")

app = FastAPI()

@app.get("/")
def root():
    return {"msg": "root"}

@app.get("/welcome")
def welcome():
    return {"message": "Welcome to the FastAPI application!"}

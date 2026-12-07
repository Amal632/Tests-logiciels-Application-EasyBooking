from fastapi import FastAPI

app = FastAPI(title="EasyBooking")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

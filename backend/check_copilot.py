"""Opt-in connectivity check. No conversation, incident or evidence is sent."""
import httpx
from fastapi import HTTPException
from .cloud_chat import reply

if __name__=="__main__":
    try:
        answer=reply("Reply with the word ready.",None,[])
    except HTTPException as error:
        raise SystemExit(error.detail) from None
    if answer:
        print("Groq returned a response from GPT-OSS 20B.")

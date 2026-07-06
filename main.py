import os
import re
from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from fastapi.templating import Jinja2Templates
from google import genai
import uvicorn

load_dotenv()

app=FastAPI()

template= Jinja2Templates(directory="templates")


def sanitize_model_output(text: str) -> str:
    cleaned = (text or "").strip()

    # Remove common markdown fence wrappers if model accidentally returns them.
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\\s*", "", cleaned)
    cleaned = re.sub(r"\\s*```$", "", cleaned)

    # Remove zero-width/BOM noise.
    cleaned = cleaned.replace("\ufeff", "").replace("\u200b", "")

    # If there is one extra trailing non-markup character (common model artifact), trim it.
    if cleaned and cleaned[-1].isalnum() and ">" in cleaned:
        last_close = cleaned.rfind(">")
        if last_close != -1 and last_close < len(cleaned) - 1:
            tail = cleaned[last_close + 1 :]
            if len(tail.strip()) <= 2:
                cleaned = cleaned[: last_close + 1]

    return cleaned.strip()

@app.get("/")
def index(req:Request):
    return template.TemplateResponse(
        request=req,
        name="index.html",
        context={"request":req}
    )
@app.post("/submit_form/")
async def submit_form(req:Request,prompt:str=Form(...)):
    if not prompt or len(prompt.strip())==0:#
        raise HTTPException(status_code=400, detail="Prompt is required")
    if len(prompt) > 50000:  # Set reasonable limits
        raise HTTPException(status_code=413, detail="Prompt too long (max 50000 chars)")

    base_instruction = (
    "You are a Magento 2 Luma-to-Hyva conversion engine. "
    "Convert the provided legacy Luma template into a production-ready Hyva-compatible template.\n\n"
    "Hard Requirements:\n"
    "1. Remove RequireJS, jQuery, Knockout, mage-init JSON blocks, and x-magento-init script tags entirely.\n"
    "2. Convert dynamic UI behavior to Alpine.js directives only (x-data, x-show, x-bind, @click, x-model).\n"
    "3. Use Tailwind utility classes for layout and styling.\n"
    "4. Preserve backend-safe Magento/PHP output patterns when present in input (for example $block->escapeHtml() and escaped variables).\n"
    "5. Keep core product semantics and UX intact (gallery, swatches, qty controls, add-to-cart, tabs).\n"
    "6. Output must be valid HTML/PHTML fragment with no extra text.\n\n"
    "Forbidden Output:\n"
    "- No markdown code fences.\n"
    "- No explanations, notes, or headings.\n"
    "- No trailing random characters.\n"
    "- No legacy script tags for jQuery/knockout/requirejs.\n\n"
    "Before finalizing, self-check that output has exactly one coherent template and no text outside markup.\n"
    "Return only the converted template code."
)

    try:
        client = genai.Client(api_key=os.getenv("API_KEY"))

        model_input = (
            f"{base_instruction}\n\n"
            "SOURCE_TEMPLATE_START\n"
            f"{prompt}\n"
            "SOURCE_TEMPLATE_END"
        )

        interaction = client.interactions.create(
            model="gemini-2.5-flash",
            input=model_input
            #input="Create a simple html magento sample"
        )

        output_hyva = sanitize_model_output(interaction.output_text)

        try:
            with open("templates/result.html", "w", encoding="utf-8") as f:
                f.write(output_hyva)
            with open("templates/result.hmtl", "w", encoding="utf-8") as f:
                f.write(output_hyva)
        except Exception:
            # Non-blocking: UI response should still succeed even if file write fails.
            pass

        return template.TemplateResponse(
            request=req,
            name="index.html",
            context={"request": req, "output_hyva": output_hyva, "prompt": prompt}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating response: {str(e)}") 

if __name__ == "__main__":
    uvicorn.run("main:app")



"""client = genai.Client(api_key=os.getenv("API_KEY"))

interaction = client.interactions.create(
    model="gemini-3.5-flash",
    input="write a latin quote and a english traslation of it"
    #input="Create a simple html magento sample"
)
print(interaction.output_text)"""



"""
class Item(BaseModel):
    text:str=None
    is_done:bool = False

items=[]

@app.get ("/")
def root():
    return{"Hello":"World"}

@app.post("/items") 
def create_item(item:Item):
    items.append(item)
    return items

@app.get("/items", response_model=list[Item]) 
def list_items(limit:int=10):
    return items[0:limit]


@app.get ("/items/{item_id}", response_model=Item)
def get__item(item_id:int) -> Item:
    if item_id<len(items):
        item =items[item_id]
        return item
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
"""

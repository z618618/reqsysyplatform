import json
import dashscope
import openai
from http import HTTPStatus
from app.core.config import settings
from typing import Optional, Dict, Any, List
from sqlalchemy.future import select

class LLMClient:
    def __init__(self, model: str = "qwen-turbo"):
        self.default_model = model

    def get_config(self, provided_api_key: str = None, provided_model: str = None, provided_base_url: str = None):
        """
        Helper to determine which key/model to use.
        Priority: Provided > Settings (Env)
        """
        api_key = provided_api_key or settings.DASHSCOPE_API_KEY
        model = provided_model or self.default_model
        base_url = provided_base_url # Base URL usually doesn't have a default env var in this setup, or we could add one
        return api_key, model, base_url

    def call(self, prompt: str, system_prompt: str = "You are a helpful assistant.", history: list = None, 
             api_key: str = None, model: str = None, base_url: str = None, is_json: bool = False) -> str:
        
        # 1. Resolve Config
        final_api_key, final_model, final_base_url = self.get_config(api_key, model, base_url)

        if not final_api_key:
            print("WARNING: No API KEY provided. Returning mock response.")
            if is_json:
                return json.dumps([
                    {
                        "content": "这是一个模拟的需求点，请在配置页面设置有效的 API Key 以获取 AI 分析结果。",
                        "type": "Functional",
                        "risks": ["未配置 API Key"],
                        "suggestions": ["前往‘大模型配置’页面配置 DashScope 或 OpenAI API Key"]
                    }
                ], ensure_ascii=False)
            return "这是 LLM 的模拟回复。请配置 API KEY 以启用真实调用。"

        # 2. Prepare Messages
        messages = [{'role': 'system', 'content': system_prompt}]
        if history:
            messages.extend(history)
        messages.append({'role': 'user', 'content': prompt})

        # 3. Call API
        try:
            if final_base_url:
                # Handle potential doubling of /chat/completions
                processed_base_url = final_base_url.strip()
                if processed_base_url.endswith("/chat/completions"):
                    processed_base_url = processed_base_url[:-len("/chat/completions")]
                if processed_base_url.endswith("/"):
                    processed_base_url = processed_base_url[:-1]

                # Use OpenAI compatible client if base_url is provided
                client = openai.OpenAI(
                    api_key=final_api_key,
                    base_url=processed_base_url
                )
                response = client.chat.completions.create(
                    model=final_model,
                    messages=messages
                )
                return response.choices[0].message.content
            else:
                # Use DashScope client (Default)
                response = dashscope.Generation.call(
                    model=final_model,
                    messages=messages,
                    result_format='message',
                    api_key=final_api_key 
                )
                if response.status_code == HTTPStatus.OK:
                    return response.output.choices[0].message.content
                else:
                    raise Exception(f"LLM Error: {response.code} - {response.message}")
        except Exception as e:
            raise Exception(f"LLM Call Failed: {str(e)}")

    def call_json(self, prompt: str, system_prompt: str, api_key: str = None, model: str = None, base_url: str = None) -> Any:
        json_prompt = prompt + "\n\nIMPORTANT: Return ONLY valid JSON. No Markdown code blocks. No explanations."
        content = self.call(json_prompt, system_prompt, api_key=api_key, model=model, base_url=base_url, is_json=True)
        
        cleaned_content = content.strip()
        if cleaned_content.startswith("```json"):
            cleaned_content = cleaned_content[7:]
        if cleaned_content.startswith("```"):
            cleaned_content = cleaned_content[3:]
        if cleaned_content.endswith("```"):
            cleaned_content = cleaned_content[:-3]
        
        cleaned_content = cleaned_content.strip()
        
        try:
            return json.loads(cleaned_content)
        except json.JSONDecodeError:
            print(f"JSON Parse Error. Content: {cleaned_content}")
            raise Exception("Failed to parse JSON from LLM response")

llm_client = LLMClient()

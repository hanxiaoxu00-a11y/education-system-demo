import enum

from openai import OpenAI

from config import settings

DEEPSEEK_KEY = settings.DEEPSEEK_KEY
DEEPSEEK_URL = settings.DEEPSEEK_URL

class DS_MODEL(enum.Enum):
    flash="deepseek-flash"
    pro="deepseek-pro"

def ask_deepseek(user_question:str,sys_tip:str,model:str=DS_MODEL.flash.value,key:str=DEEPSEEK_KEY,url:str=DEEPSEEK_URL):
    client = OpenAI(
        api_key=key,
        base_url=url,
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": sys_tip},
            {"role": "user", "content": user_question},
        ],
        stream=False,
        reasoning_effort="high",
        extra_body={"thinking": {"type": "enabled"}}
    )
    return response


if __name__ == '__main__':

    user_question = '你是谁'
    sys_tip = ''
    response = ask_deepseek(model=DS_MODEL.flash.value,user_question=user_question,sys_tip=sys_tip)

    print(response.choices[0].message.content)


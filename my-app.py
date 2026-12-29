import qwen
reply = qwen.client().chat.completions.create(
 model=qwen.model(),
 messages=[{"role": "system", "content": "You are a friendly tutor."}],
 max_tokens=200,
 temperature=0.2
)
print(reply.choices[0].message.content)
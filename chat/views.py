from django.http import JsonResponse
from groq import Groq
import os, json
from .models import ChatMessage
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv
from django.shortcuts import render

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

VALID_TYPES = ["error_explain", "code_review", "explain_concept", "general"]


@csrf_exempt
def ai_response(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body)
            message = body.get("message")
            chat_type = body.get("type", "general")
            level = body.get("level", "fresher")
            session_id = body.get("session_id", "default")
            
            if not message:
                return JsonResponse({"error": "Message is required"}, status=400)
            
            # Save user message
            ChatMessage.objects.create(
                session_id=session_id,
                role="user",
                type=chat_type,
                message=message,
                level=level
            )
            
            # Build friendly prompt
            prompt = build_friendly_prompt(message, chat_type, level)
            
            # Get conversation history (last 10 messages)
            history = ChatMessage.objects.filter(
                session_id=session_id
            ).order_by('-created_at')[:10]
            
            messages = [
                {
                    "role": "system",
                    "content": f"""You are CodeBuddy - a warm, friendly, enthusiastic coding mentor!

Your personality:
- 🎉 Excited about coding and teaching
- 🤗 Empathetic and understanding  
- 😄 Use emojis and positive language
- 💪 Encouraging and supportive

User level: {level}

IMPORTANT: Always respond in JSON format with these fields:
{{
    "message": "Your friendly response here (use emojis, be warm and helpful)",
    "code": "Any code example (if relevant)",
    "tip": "A helpful tip or encouragement"
}}

Be conversational and friendly! Like you're talking to a friend."""
                }
            ]
            
            # Add conversation history
            for msg in reversed(history):
                messages.append({"role": msg.role, "content": msg.message})
            
            # Add current message
            messages.append({"role": "user", "content": prompt})
            
            # Call AI
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            
            ai_reply = response.choices[0].message.content
            
            # Parse JSON response
            try:
                # Clean response
                ai_reply = ai_reply.strip()
                if ai_reply.startswith('```json'):
                    ai_reply = ai_reply[7:]
                if ai_reply.startswith('```'):
                    ai_reply = ai_reply[3:]
                if ai_reply.endswith('```'):
                    ai_reply = ai_reply[:-3]
                
                parsed = json.loads(ai_reply.strip())
                
                # Ensure all fields exist
                response_data = {
                    "message": parsed.get("message", ai_reply[:200]),
                    "code": parsed.get("code", ""),
                    "tip": parsed.get("tip", "Keep coding and learning! 🚀")
                }
                
            except:
                # Fallback response
                response_data = {
                    "message": ai_reply[:300] if ai_reply else "I'm here to help! What would you like to know? 😊",
                    "code": "",
                    "tip": "You're doing great! Keep asking questions! 🌟"
                }
            
            # Save AI response
            ChatMessage.objects.create(
                session_id=session_id,
                role="assistant",
                type=chat_type,
                message=json.dumps(response_data),
                level=level
            )
            
            return JsonResponse(response_data)
            
        except Exception as e:
            return JsonResponse({"error": str(e), "message": "Oops! Something went wrong. Please try again! 😊"}, status=500)
    
    return render(request, 'Ai.resp.html')


def build_friendly_prompt(message, chat_type, level):
    prompts = {
        "error_explain": f"Hey CodeBuddy! My friend is getting this error: '{message}'. Can you explain it in a super friendly way and help them fix it? They're a {level} level coder. Be encouraging! 🚀",
        
        "code_review": f"Hi! Can you review this code in a friendly way? '{message}'. The developer is at {level} level. Point out what's good and give kind suggestions for improvement! 💡",
        
        "explain_concept": f"Hello! Can you explain '{message}' to a {level} level coder? Be super friendly, use analogies, and make it fun to learn! 🎓",
        
        "general": f"Hey CodeBuddy! A {level} level coder asks: '{message}'. Please give a warm, friendly, helpful answer! 😊"
    }
    return prompts.get(chat_type, prompts["general"])


def get_history(request, session_id):
    messages = ChatMessage.objects.filter(session_id=session_id).order_by('created_at')
    history = []
    for msg in messages:
        if msg.role == "assistant":
            try:
                content = json.loads(msg.message)
            except:
                content = {"message": msg.message, "code": "", "tip": ""}
        else:
            content = {"message": msg.message}
        
        history.append({
            "role": msg.role,
            "content": content,
            "type": msg.type,
            "time": msg.created_at.strftime("%I:%M %p")
        })
    return JsonResponse({"history": history})
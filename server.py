import http.server
import socketserver
import json
import boto3
import re

PORT = 8000
REGION = "us-east-1"
KNOWLEDGE_BASE_ID = "5CPCTFUIKB"

# AWS Clients
bedrock_agent = boto3.client('bedrock-agent-runtime', region_name=REGION)
bedrock = boto3.client('bedrock-runtime', region_name=REGION)

class VoiceBotHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.path = '/index.html'
        return http.server.SimpleHTTPRequestHandler.do_GET(self)
    
    def do_POST(self):
        if self.path == '/api/chat':
            length = int(self.headers['Content-Length'])
            data = json.loads(self.rfile.read(length))
            question = data.get('message', '')
            
            print(f"\n{'='*60}")
            print(f"👤 USER: {question}")
            print(f"{'='*60}")
            
            # STEP 1: Retrieve documents from Knowledge Base
            print("📚 STEP 1: Searching Knowledge Base...")
            context = search_knowledge_base(question)
            
            if context:
                print(f"✅ Found {len(context)} characters of relevant content")
            else:
                print("⚠️ No relevant content found in KB")
            
            # STEP 2: Generate answer using Nova Lite
            print("🤖 STEP 2: Generating answer with AI...")
            answer = generate_answer(question, context)
            
            print(f"📝 ANSWER: {answer[:200]}...")
            print(f"{'='*60}\n")
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'response': answer}).encode('utf-8'))

def search_knowledge_base(question):
    """Step 1: Retrieve relevant documents from Knowledge Base"""
    try:
        response = bedrock_agent.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalQuery={'text': question},
            retrievalConfiguration={
                'vectorSearchConfiguration': {
                    'numberOfResults': 8
                }
            }
        )
        
        context_parts = []
        for result in response.get('retrievalResults', []):
            text = result['content']['text']
            score = result.get('score', 0)
            if text and len(text) > 20:
                context_parts.append(f"[Relevance: {score:.2f}]\n{text}")
                print(f"   📄 Retrieved chunk (score: {score:.2f})")
        
        if context_parts:
            return "\n\n---\n\n".join(context_parts)
        return ""
        
    except Exception as e:
        print(f"❌ KB Search Error: {e}")
        return ""

def generate_answer(question, context):
    """Step 2: Generate answer using Amazon Nova Lite"""
    try:
        q_lower = question.lower()
        is_pricing = any(term in q_lower for term in ['free tier', 'pricing', 'price', 'cost', 'how much'])
        
        if context:
            if is_pricing:
                prompt = f"""You are an AWS expert voice assistant. Answer using ONLY the information below.

INFORMATION:
{context}

QUESTION: {question}

INSTRUCTIONS: Answer in 4-6 detailed sentences. Include specific numbers if relevant. Be conversational and helpful.

ANSWER:"""
            else:
                prompt = f"""You are a helpful voice assistant. Answer using ONLY the information below.

INFORMATION:
{context}

QUESTION: {question}

INSTRUCTIONS: Answer in 3-5 detailed sentences. Be natural and conversational. Include specific details.

ANSWER:"""
        else:
            prompt = f"""Answer this question naturally and thoroughly (3-5 sentences):

QUESTION: {question}

Be helpful, accurate, and conversational."""

        # Use Amazon Nova Lite (confirmed working)
        response = bedrock.invoke_model(
            modelId='amazon.nova-lite-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "messages": [
                    {
                        "role": "user",
                        "content": [{"text": prompt}]
                    }
                ]
            })
        )
        result = json.loads(response['body'].read())
        answer = result['output']['message']['content'][0]['text']
        
        # Clean up any XML tags
        answer = re.sub(r'<[^>]+>', '', answer)
        return answer.strip()
        
    except Exception as e:
        print(f"❌ Generation Error: {e}")
        return get_fallback(question)

def get_fallback(question):
    """Simple fallback if AI fails"""
    q = question.lower()
    if any(w in q for w in ['hello', 'hi', 'hey', 'namaste']):
        return "Hello! I'm your voice assistant. How can I help you today?"
    if any(w in q for w in ['how are you']):
        return "I'm doing great! Thanks for asking. What can I do for you?"
    if any(w in q for w in ['what can you do', 'help']):
        return "I can answer questions about cloud computing, AWS Free Tier, healthcare, weather in Kakinada, industries in India, and general knowledge. Just ask me anything!"
    return "I'm your voice assistant. Could you please rephrase your question?"

if __name__ == '__main__':
    with socketserver.TCPServer(("", PORT), VoiceBotHandler) as httpd:
        print("=" * 70)
        print("🎤 VOICE BOT - RAG with Amazon Nova Lite")
        print("=" * 70)
        print(f"📍 Open in your browser: http://localhost:{PORT}")
        print(f"📚 Knowledge Base ID: {KNOWLEDGE_BASE_ID}")
        print("✅ Step 1: Retrieve documents from KB")
        print("✅ Step 2: Generate answer with Nova Lite")
        print("🛑 Press Ctrl+C to stop")
        print("=" * 70)
        httpd.serve_forever()
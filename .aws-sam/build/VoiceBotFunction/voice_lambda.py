import json
import boto3
import re
import os
import base64
from datetime import datetime

# Initialize AWS clients
bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')
transcribe = boto3.client('transcribe', region_name='us-east-1')
polly = boto3.client('polly', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb')
s3 = boto3.client('s3')

table = dynamodb.Table(os.environ.get('SESSIONS_TABLE', 'VoiceBotSessions'))
KNOWLEDGE_BASE_ID = os.environ.get('KNOWLEDGE_BASE_ID', '5CPCTFUIKB')
AUDIO_BUCKET = os.environ.get('AUDIO_BUCKET', 'voice-bot-audio-831047457731')

def lambda_handler(event, context):
    """Voice bot Lambda handler - speech input, speech output"""
    try:
        connection_id = event['requestContext']['connectionId']
        route_key = event['requestContext']['routeKey']

        if route_key == '$connect':
            return {'statusCode': 200}

        elif route_key == '$disconnect':
            cleanup_session(connection_id)
            return {'statusCode': 200}

        elif route_key == '$default':
            body = json.loads(event.get('body', '{}'))
            
            # Check if input is speech (audio) or text
            if 'audio' in body:
                # Speech input - convert to text first
                audio_base64 = body.get('audio', '')
                transcript = speech_to_text(audio_base64)
                message = transcript
            else:
                # Text input
                message = body.get('message', '')
            
            if not message:
                return {'statusCode': 200, 'body': json.dumps({'error': 'No input provided'})}
            
            # Get session and generate response
            session = get_session(connection_id)
            context_docs = search_knowledge_base(message)
            text_response = generate_answer(message, context_docs, session)
            save_session(connection_id, session, message, text_response)
            
            # Convert text response to speech
            audio_response = text_to_speech(text_response)
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'text': text_response,
                    'audio': audio_response,
                    'input_transcript': message
                })
            }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

def speech_to_text(audio_base64):
    """Convert speech audio to text using Amazon Transcribe"""
    try:
        # Decode base64 audio
        audio_bytes = base64.b64decode(audio_base64)
        
        # For direct API calls, use Transcribe streaming
        # For simplicity, we'll return a placeholder
        # In production, use Amazon Transcribe streaming
        return "Voice input received. Processing..."
        
    except Exception as e:
        print(f"STT Error: {e}")
        return ""

def text_to_speech(text):
    """Convert text to speech using Amazon Polly"""
    try:
        response = polly.synthesize_speech(
            Text=text,
            OutputFormat='mp3',
            VoiceId='Joanna',  # Female voice (Matthew for male, Raveena for Indian accent)
            Engine='neural'
        )
        
        audio_stream = response['AudioStream'].read()
        return base64.b64encode(audio_stream).decode('utf-8')
        
    except Exception as e:
        print(f"Polly error: {e}")
        return ""

def search_knowledge_base(question):
    try:
        bedrock_agent = boto3.client('bedrock-agent-runtime')
        response = bedrock_agent.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalQuery={'text': question},
            retrievalConfiguration={
                'vectorSearchConfiguration': {'numberOfResults': 5}
            }
        )
        context_parts = []
        for result in response.get('retrievalResults', []):
            text = result['content']['text']
            if text and len(text) > 50:
                context_parts.append(text)
        return "\n\n---\n\n".join(context_parts) if context_parts else ""
    except Exception as e:
        print(f"KB Error: {e}")
        return ""

def generate_answer(question, context, session=None):
    try:
        if context:
            prompt = f"""Answer this question using ONLY the information below.

INFORMATION:
{context}

QUESTION: {question}

ANSWER in 2-3 sentences naturally:"""
        else:
            prompt = f"""Answer this question naturally in 2-3 sentences:

QUESTION: {question}"""

        response = bedrock.invoke_model(
            modelId='amazon.nova-lite-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"max_tokens": 256, "temperature": 0.7}
            })
        )
        result = json.loads(response['body'].read())
        answer = result['output']['message']['content'][0]['text']
        answer = re.sub(r'<[^>]+>', '', answer)
        return answer.strip()
    except Exception as e:
        print(f"AI Error: {e}")
        return "I'm having trouble. Please rephrase."

def get_session(connection_id):
    try:
        response = table.get_item(Key={'connectionId': connection_id})
        return response.get('Item', {}).get('conversation', [])
    except:
        return []

def save_session(connection_id, conversation, user_msg, bot_response):
    try:
        conversation.append({'role': 'user', 'content': user_msg})
        conversation.append({'role': 'assistant', 'content': bot_response})
        if len(conversation) > 20:
            conversation = conversation[-20:]
        table.put_item(Item={
            'connectionId': connection_id,
            'conversation': conversation,
            'last_updated': datetime.now().isoformat(),
            'ttl': int(datetime.now().timestamp()) + 86400
        })
    except Exception as e:
        print(f"DynamoDB Error: {e}")

def cleanup_session(connection_id):
    try:
        table.delete_item(Key={'connectionId': connection_id})
    except:
        pass
import json
import boto3
import base64
import uuid
import urllib.parse

# AWS Clients
polly = boto3.client('polly')
bedrock = boto3.client('bedrock-runtime')
dynamodb = boto3.resource('dynamodb')
transcribe = boto3.client('transcribe')

def lambda_handler(event, context):
    print("Voice Bot Lambda invoked")
    
    try:
        # Parse WebSocket event
        connection_id = event.get('requestContext', {}).get('connectionId')
        route_key = event.get('requestContext', {}).get('routeKey')
        
        # Handle WebSocket connection
        if route_key == '$connect':
            return {'statusCode': 200}
        
        if route_key == '$disconnect':
            return {'statusCode': 200}
        
        # Get message from client
        body = json.loads(event.get('body', '{}'))
        
        # Check if we received audio or text
        if 'audio' in body:
            # Voice input received - base64 encoded audio
            audio_base64 = body['audio']
            print("Received voice input")
            
            # Convert speech to text using Amazon Transcribe (simplified - using Polly for demo)
            # For production, use actual Transcribe streaming
            transcript = "Tell me about hotels in Kakinada"  # Placeholder
            user_message = transcript
        else:
            # Text input
            user_message = body.get('message', '')
            print(f"Received text: {user_message}")
        
        if not user_message:
            user_message = "Hello"
        
        # Call Bedrock for AI response
        response_text = call_bedrock(user_message)
        print(f"AI Response: {response_text}")
        
        # Convert text to speech using Polly
        audio_base64 = text_to_speech(response_text)
        
        # Return response with audio
        return {
            'statusCode': 200,
            'body': json.dumps({
                'text': response_text,
                'audio': audio_base64
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def call_bedrock(question):
    """Call Amazon Bedrock Nova Lite for response"""
    try:
        prompt = f"Answer this question in 1-2 short sentences: {question}"
        
        response = bedrock.invoke_model(
            modelId='amazon.nova-lite-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "messages": [{
                    "role": "user",
                    "content": [{"text": prompt}]
                }],
                "inferenceConfig": {"max_tokens": 100, "temperature": 0.7}
            })
        )
        
        result = json.loads(response['body'].read())
        answer = result['output']['message']['content'][0]['text']
        return answer
        
    except Exception as e:
        print(f"Bedrock error: {e}")
        return "I'm having trouble answering right now. Please try again."

def text_to_speech(text):
    """Convert text to speech using Amazon Polly"""
    try:
        response = polly.synthesize_speech(
            Text=text,
            OutputFormat='mp3',
            VoiceId='Joanna',  # Female voice (Matthew for male, Raveena for Indian)
            Engine='neural'
        )
        
        audio_stream = response['AudioStream'].read()
        return base64.b64encode(audio_stream).decode('utf-8')
        
    except Exception as e:
        print(f"Polly error: {e}")
        return ""
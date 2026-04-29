import json
import boto3
import base64

polly = boto3.client('polly')
bedrock = boto3.client('bedrock-runtime')

def lambda_handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        user_message = body.get('message', 'Hello')
        
        response_text = get_ai_response(user_message)
        audio_base64 = text_to_speech(response_text)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'response': response_text,
                'audio': audio_base64
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def get_ai_response(question):
    try:
        prompt = f"Answer this briefly: {question}"
        response = bedrock.invoke_model(
            modelId='amazon.nova-lite-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"max_tokens": 100}
            })
        )
        result = json.loads(response['body'].read())
        return result['output']['message']['content'][0]['text']
    except Exception as e:
        return "I'm having trouble answering."

def text_to_speech(text):
    try:
        response = polly.synthesize_speech(
            Text=text,
            OutputFormat='mp3',
            VoiceId='Joanna',
            Engine='neural'
        )
        audio_stream = response['AudioStream'].read()
        return base64.b64encode(audio_stream).decode('utf-8')
    except Exception as e:
        return ""
import boto3
import time

print("=" * 60)
print("🤖 CREATING LEX VOICE BOT")
print("=" * 60)

REGION = "us-east-1"
KB_ID = input("Enter your Knowledge Base ID: ").strip()
ROLE_ARN = "arn:aws:iam::831047457731:role/VoiceBotRole"

lex = boto3.client('lexv2-models', region_name=REGION)

# Create bot
try:
    response = lex.create_bot(
        botName="VoiceAssistantBot",
        description="AI voice assistant with 3 knowledge documents",
        roleArn=ROLE_ARN,
        dataPrivacy={'childDirected': False},
        idleSessionTTLInSeconds=300,
        botType='Bot'
    )
    bot_id = response['botId']
    print(f"✅ Bot created: {bot_id}")
except Exception as e:
    print(f"Error: {e}")
    exit(1)

time.sleep(10)

# Create locale
try:
    lex.create_bot_locale(
        botId=bot_id, botVersion='DRAFT', localeId='en_US',
        nluIntentConfidenceThreshold=0.40
    )
    print(f"✅ Locale created")
except Exception as e:
    print(f"Error: {e}")

time.sleep(15)

# Add QnAIntent
try:
    lex.create_intent(
        botId=bot_id, botVersion='DRAFT', localeId='en_US',
        intentName='AMAZON.QnAIntent', parentIntentSignature='AMAZON.QnAIntent',
        description='Answers using knowledge base',
        qnAIntentConfiguration={
            'bedrockKnowledgeBaseConfiguration': {
                'knowledgeBaseArn': f'arn:aws:bedrock:{REGION}:831047457731:knowledge-base/{KB_ID}'
            }
        }
    )
    print(f"✅ QnAIntent added")
except Exception as e:
    print(f"Error: {e}")

# Build bot
try:
    lex.build_bot_locale(botId=bot_id, botVersion='DRAFT', localeId='en_US')
    print(f"✅ Bot build started")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print(f"🎉 LEX BOT CREATED! Bot ID: {bot_id}")
print("=" * 60)
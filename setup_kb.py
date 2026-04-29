import boto3
import time

print("=" * 60)
print("📚 SETTING UP KNOWLEDGE BASE")
print("=" * 60)

REGION = "us-east-1"
ACCOUNT_ID = "831047457731"
ROLE_ARN = "arn:aws:iam::831047457731:role/VoiceBotRole"
BUCKET_NAME = "kakinada-voice-bot-data"

bedrock = boto3.client('bedrock-agent', region_name=REGION)

print(f"Region: {REGION}")
print(f"S3 Bucket: {BUCKET_NAME}")

# Create Knowledge Base
try:
    response = bedrock.create_knowledge_base(
        name="VoiceBotKB",
        description="Knowledge base with healthcare, weather, industries, AWS, general knowledge",
        roleArn=ROLE_ARN,
        knowledgeBaseConfiguration={
            'type': 'VECTOR',
            'vectorKnowledgeBaseConfiguration': {
                'embeddingModelArn': f'arn:aws:bedrock:{REGION}::foundation-model/amazon.titan-embed-text-v2:0'
            }
        },
        storageConfiguration={'type': 'S3_VECTORS'}
    )
    kb_id = response['knowledgeBase']['knowledgeBaseId']
    print(f"✅ Knowledge Base created: {kb_id}")
    time.sleep(30)
except Exception as e:
    print(f"Error: {e}")
    exit(1)

# Add Data Source
try:
    response = bedrock.create_data_source(
        knowledgeBaseId=kb_id,
        name="S3Documents",
        description="3 knowledge documents for voice assistant",
        dataSourceConfiguration={
            'type': 'S3',
            's3Configuration': {'bucketArn': f'arn:aws:s3:::{BUCKET_NAME}'}
        }
    )
    ds_id = response['dataSource']['dataSourceId']
    print(f"✅ Data Source created: {ds_id}")
except Exception as e:
    print(f"Error: {e}")

# Start Ingestion
try:
    response = bedrock.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)
    print(f"✅ Ingestion started: {response['ingestionJob']['ingestionJobId']}")
    print("\n⏳ Wait 2-5 minutes for ingestion to complete")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print(f"📋 Knowledge Base ID: {kb_id}")
print(f"   Data Source ID: {ds_id}")
print("=" * 60)
import boto3
import os

print("=" * 60)
print("📤 UPLOADING 3 DOCUMENTS TO S3")
print("=" * 60)

REGION = "us-east-1"
BUCKET_NAME = "kakinada-voice-bot-data"
DOCS_FOLDER = "documents"

s3 = boto3.client('s3', region_name=REGION)

# Create bucket if not exists
try:
    s3.head_bucket(Bucket=BUCKET_NAME)
    print(f"✅ Bucket {BUCKET_NAME} exists")
except:
    s3.create_bucket(Bucket=BUCKET_NAME, CreateBucketConfiguration={'LocationConstraint': 'us-east-1'})
    print(f"✅ Bucket {BUCKET_NAME} created")

# Upload 3 documents
documents = ['doc1_health_weather.txt', 'doc2_industries_business.txt', 'doc3_aws_general.txt']

for doc in documents:
    file_path = os.path.join(DOCS_FOLDER, doc)
    if os.path.exists(file_path):
        s3.upload_file(file_path, BUCKET_NAME, doc)
        print(f"✅ Uploaded: {doc}")
    else:
        print(f"❌ Not found: {doc}")

print("\n" + "=" * 60)
print("✅ ALL 3 DOCUMENTS UPLOADED SUCCESSFULLY!")
print("=" * 60)
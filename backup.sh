#!/bin/bash

# AdoptAI Community Pro - Backup Script
# This script creates automated backups of the database and user data

set -e

# Configuration
BACKUP_DIR="/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-30}

# Database configuration
DB_HOST="postgres"
DB_NAME="adoptai_community_pro"
DB_USER="adoptai_user"

echo "🔄 Starting backup process at $(date)"

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

# Database backup
echo "📊 Creating database backup..."
pg_dump -h $DB_HOST -U $DB_USER -d $DB_NAME --no-password --verbose \
    --format=custom --compress=9 \
    > $BACKUP_DIR/database_backup_$TIMESTAMP.dump

# Verify backup
if [ -f "$BACKUP_DIR/database_backup_$TIMESTAMP.dump" ]; then
    BACKUP_SIZE=$(du -h "$BACKUP_DIR/database_backup_$TIMESTAMP.dump" | cut -f1)
    echo "✅ Database backup created successfully: database_backup_$TIMESTAMP.dump ($BACKUP_SIZE)"
else
    echo "❌ Database backup failed!"
    exit 1
fi

# Create a compressed archive of user uploads (if directory exists)
if [ -d "/app/uploads" ]; then
    echo "📁 Creating uploads backup..."
    tar -czf $BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz -C /app uploads/
    
    if [ -f "$BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz" ]; then
        UPLOADS_SIZE=$(du -h "$BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz" | cut -f1)
        echo "✅ Uploads backup created successfully: uploads_backup_$TIMESTAMP.tar.gz ($UPLOADS_SIZE)"
    else
        echo "⚠️ Uploads backup failed, but continuing..."
    fi
fi

# Create backup manifest
echo "📋 Creating backup manifest..."
cat > $BACKUP_DIR/backup_manifest_$TIMESTAMP.json << EOF
{
    "timestamp": "$TIMESTAMP",
    "date": "$(date -Iseconds)",
    "database_backup": "database_backup_$TIMESTAMP.dump",
    "uploads_backup": "uploads_backup_$TIMESTAMP.tar.gz",
    "backup_size": {
        "database": "$(du -h $BACKUP_DIR/database_backup_$TIMESTAMP.dump | cut -f1)",
        "uploads": "$(du -h $BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz 2>/dev/null | cut -f1 || echo 'N/A')"
    },
    "retention_days": $RETENTION_DAYS
}
EOF

# Clean up old backups
echo "🧹 Cleaning up old backups (older than $RETENTION_DAYS days)..."
find $BACKUP_DIR -name "database_backup_*.dump" -mtime +$RETENTION_DAYS -delete
find $BACKUP_DIR -name "uploads_backup_*.tar.gz" -mtime +$RETENTION_DAYS -delete
find $BACKUP_DIR -name "backup_manifest_*.json" -mtime +$RETENTION_DAYS -delete

# Upload to S3 if configured
if [ ! -z "$BACKUP_S3_BUCKET" ] && [ ! -z "$AWS_ACCESS_KEY_ID" ]; then
    echo "☁️ Uploading backup to S3..."
    
    # Install AWS CLI if not present
    if ! command -v aws &> /dev/null; then
        echo "Installing AWS CLI..."
        pip install awscli
    fi
    
    # Upload database backup
    aws s3 cp $BACKUP_DIR/database_backup_$TIMESTAMP.dump \
        s3://$BACKUP_S3_BUCKET/adoptai-backups/database_backup_$TIMESTAMP.dump
    
    # Upload uploads backup if it exists
    if [ -f "$BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz" ]; then
        aws s3 cp $BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz \
            s3://$BACKUP_S3_BUCKET/adoptai-backups/uploads_backup_$TIMESTAMP.tar.gz
    fi
    
    # Upload manifest
    aws s3 cp $BACKUP_DIR/backup_manifest_$TIMESTAMP.json \
        s3://$BACKUP_S3_BUCKET/adoptai-backups/backup_manifest_$TIMESTAMP.json
    
    echo "✅ Backup uploaded to S3 successfully"
fi

# Display backup summary
echo ""
echo "📊 Backup Summary:"
echo "  Timestamp: $TIMESTAMP"
echo "  Database backup: database_backup_$TIMESTAMP.dump"
echo "  Uploads backup: uploads_backup_$TIMESTAMP.tar.gz"
echo "  Total backups in directory: $(ls -1 $BACKUP_DIR/database_backup_*.dump | wc -l)"
echo "  Backup directory size: $(du -sh $BACKUP_DIR | cut -f1)"
echo ""
echo "✅ Backup process completed successfully at $(date)"


-- AdoptAI Community Pro - Database Initialization Script
-- This script sets up the initial database structure and data

-- Create database if it doesn't exist (handled by Docker)
-- CREATE DATABASE IF NOT EXISTS adoptai_community_pro;

-- Use the database
\c adoptai_community_pro;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create custom types
CREATE TYPE user_role AS ENUM ('user', 'creator', 'admin', 'enterprise');
CREATE TYPE subscription_tier AS ENUM ('free', 'pro', 'enterprise');
CREATE TYPE bot_category AS ENUM (
    'customer_service', 'creative', 'technical', 'analytics', 
    'education', 'productivity', 'entertainment', 'business'
);
CREATE TYPE ai_provider AS ENUM ('openai', 'anthropic', 'google', 'local');
CREATE TYPE workflow_status AS ENUM ('draft', 'active', 'paused', 'completed', 'failed');
CREATE TYPE execution_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
CREATE TYPE alert_type AS ENUM ('security', 'system', 'billing', 'usage');
CREATE TYPE alert_severity AS ENUM ('low', 'medium', 'high', 'critical');

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_subscription_tier ON users(subscription_tier);
CREATE INDEX IF NOT EXISTS idx_bots_user_id ON bots(user_id);
CREATE INDEX IF NOT EXISTS idx_bots_category ON bots(category);
CREATE INDEX IF NOT EXISTS idx_bots_is_active ON bots(is_active);
CREATE INDEX IF NOT EXISTS idx_workflows_user_id ON workflows(user_id);
CREATE INDEX IF NOT EXISTS idx_workflows_status ON workflows(status);
CREATE INDEX IF NOT EXISTS idx_marketplace_listings_is_published ON marketplace_listings(is_published);
CREATE INDEX IF NOT EXISTS idx_marketplace_listings_category ON marketplace_listings(category);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);

-- Insert default subscription plans
INSERT INTO subscription_plans (
    id, name, price_monthly, price_yearly, features, limits, is_active
) VALUES 
(
    uuid_generate_v4(),
    'Free',
    0,
    0,
    '{"bots": 3, "workflows": 5, "api_calls": 1000, "storage": 104857600, "support": "community"}',
    '{"max_bots": 3, "max_workflows": 5, "max_api_calls_monthly": 1000, "max_storage_bytes": 104857600}',
    true
),
(
    uuid_generate_v4(),
    'Pro',
    2900,
    29000,
    '{"bots": 25, "workflows": 50, "api_calls": 10000, "storage": 1073741824, "support": "priority", "marketplace": true, "analytics": true}',
    '{"max_bots": 25, "max_workflows": 50, "max_api_calls_monthly": 10000, "max_storage_bytes": 1073741824}',
    true
),
(
    uuid_generate_v4(),
    'Enterprise',
    9900,
    99000,
    '{"bots": "unlimited", "workflows": "unlimited", "api_calls": "unlimited", "storage": "unlimited", "support": "dedicated", "marketplace": true, "analytics": true, "white_label": true, "custom_integrations": true}',
    '{"max_bots": -1, "max_workflows": -1, "max_api_calls_monthly": -1, "max_storage_bytes": -1}',
    true
);

-- Insert default bot templates
INSERT INTO bot_templates (
    id, name, description, category, system_prompt, default_config, is_active
) VALUES
(
    uuid_generate_v4(),
    'Customer Service Assistant',
    'Professional customer support bot with multilingual capabilities',
    'customer_service',
    'You are a helpful and professional customer service assistant. Always be polite, empathetic, and solution-oriented. If you cannot resolve an issue, escalate it appropriately.',
    '{"ai_provider": "openai", "ai_model": "gpt-3.5-turbo", "temperature": 0.7, "max_tokens": 500}',
    true
),
(
    uuid_generate_v4(),
    'Creative Writing Assistant',
    'AI assistant for creative writing, storytelling, and content creation',
    'creative',
    'You are a creative writing assistant specializing in storytelling, character development, and narrative structure. Help users craft compelling stories and improve their writing.',
    '{"ai_provider": "openai", "ai_model": "gpt-4", "temperature": 0.9, "max_tokens": 1000}',
    true
),
(
    uuid_generate_v4(),
    'Code Review Assistant',
    'AI assistant for code review, debugging, and programming help',
    'technical',
    'You are an expert programming assistant. Review code for bugs, suggest improvements, explain complex concepts, and help with debugging. Always provide clear explanations.',
    '{"ai_provider": "anthropic", "ai_model": "claude-3-sonnet", "temperature": 0.3, "max_tokens": 1500}',
    true
),
(
    uuid_generate_v4(),
    'Data Analysis Assistant',
    'AI assistant for data analysis, statistics, and insights',
    'analytics',
    'You are a data analysis expert. Help users understand their data, create visualizations, perform statistical analysis, and derive actionable insights.',
    '{"ai_provider": "openai", "ai_model": "gpt-4", "temperature": 0.5, "max_tokens": 1200}',
    true
),
(
    uuid_generate_v4(),
    'Language Learning Tutor',
    'Interactive language learning and practice assistant',
    'education',
    'You are a friendly language tutor. Help users learn new languages through conversation, grammar explanations, and practice exercises. Adapt to their skill level.',
    '{"ai_provider": "openai", "ai_model": "gpt-3.5-turbo", "temperature": 0.8, "max_tokens": 800}',
    true
);

-- Insert default community categories
INSERT INTO community_categories (
    id, name, description, color, icon, is_active
) VALUES
(
    uuid_generate_v4(),
    'General Discussion',
    'General discussions about AI and automation',
    '#3B82F6',
    'message-circle',
    true
),
(
    uuid_generate_v4(),
    'Bot Showcase',
    'Share and discuss your AI bot creations',
    '#10B981',
    'bot',
    true
),
(
    uuid_generate_v4(),
    'Technical Help',
    'Get help with technical issues and implementation',
    '#F59E0B',
    'help-circle',
    true
),
(
    uuid_generate_v4(),
    'Feature Requests',
    'Suggest new features and improvements',
    '#8B5CF6',
    'lightbulb',
    true
),
(
    uuid_generate_v4(),
    'Announcements',
    'Official announcements and updates',
    '#EF4444',
    'megaphone',
    true
);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at (will be applied when tables are created)
-- These will be created automatically by SQLAlchemy when the models are initialized

-- Create function for generating API keys
CREATE OR REPLACE FUNCTION generate_api_key()
RETURNS TEXT AS $$
BEGIN
    RETURN 'ak_' || encode(gen_random_bytes(32), 'hex');
END;
$$ language 'plpgsql';

-- Create function for password hashing (backup, mainly handled by application)
CREATE OR REPLACE FUNCTION hash_password(password TEXT)
RETURNS TEXT AS $$
BEGIN
    RETURN crypt(password, gen_salt('bf', 12));
END;
$$ language 'plpgsql';

-- Create function to verify password
CREATE OR REPLACE FUNCTION verify_password(password TEXT, hash TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN hash = crypt(password, hash);
END;
$$ language 'plpgsql';

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO adoptai_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO adoptai_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO adoptai_user;

-- Create initial admin user (password will be hashed by application)
-- This will be handled by the application initialization

COMMIT;


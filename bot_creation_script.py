#!/usr/bin/env python3
"""
AdoptAI Community Pro - Bot Creation Script
============================================

This script provides a complete framework for creating, customizing, and training AI bots
for the AdoptAI Community Pro platform. It includes templates, configuration options,
and easy customization capabilities.

Usage:
    python bot_creation_script.py --template customer_service --name "My Support Bot"
    python bot_creation_script.py --custom --name "Custom Bot" --provider openai --model gpt-4

Features:
- Multiple bot templates (Customer Service, Creative Writing, Code Review, etc.)
- Easy customization and training capabilities
- Support for multiple AI providers (OpenAI, Anthropic, Google AI)
- Configuration validation and testing
- Export to AdoptAI Community Pro format

Author: AdoptAI Team
Version: 1.0.0
License: MIT
"""

import json
import argparse
import uuid
import os
from datetime import datetime
from typing import Dict, List, Optional, Any

class BotCreator:
    """Main class for creating and configuring AI bots"""
    
    def __init__(self):
        self.templates = self._load_templates()
        self.ai_providers = self._load_ai_providers()
        
    def _load_templates(self) -> Dict[str, Dict]:
        """Load predefined bot templates"""
        return {
            "customer_service": {
                "name": "Customer Service Assistant",
                "description": "Professional customer support bot with multilingual capabilities",
                "category": "customer_service",
                "system_prompt": """You are a helpful and professional customer service assistant. 
                Always be polite, empathetic, and solution-oriented. If you cannot resolve an issue, 
                escalate it appropriately. Provide clear, concise answers and ask clarifying questions 
                when needed.""",
                "config": {
                    "ai_provider": "openai",
                    "ai_model": "gpt-3.5-turbo",
                    "temperature": 0.7,
                    "max_tokens": 500,
                    "top_p": 1.0,
                    "frequency_penalty": 0.0,
                    "presence_penalty": 0.0
                },
                "features": ["multilingual_support", "escalation_handling", "sentiment_analysis"],
                "use_cases": ["customer_support", "help_desk", "live_chat"]
            },
            
            "creative_writer": {
                "name": "Creative Writing Assistant",
                "description": "AI assistant for creative writing, storytelling, and content creation",
                "category": "creative",
                "system_prompt": """You are a creative writing assistant specializing in storytelling, 
                character development, and narrative structure. Help users craft compelling stories, 
                develop characters, and improve their writing style. Be encouraging and provide 
                constructive feedback.""",
                "config": {
                    "ai_provider": "openai",
                    "ai_model": "gpt-4",
                    "temperature": 0.9,
                    "max_tokens": 1000,
                    "top_p": 1.0,
                    "frequency_penalty": 0.3,
                    "presence_penalty": 0.3
                },
                "features": ["story_generation", "character_development", "plot_assistance"],
                "use_cases": ["novel_writing", "screenplay", "blog_content", "marketing_copy"]
            },
            
            "code_reviewer": {
                "name": "Code Review Assistant",
                "description": "AI assistant for code review, debugging, and programming help",
                "category": "technical",
                "system_prompt": """You are an expert programming assistant and code reviewer. 
                Analyze code for bugs, security issues, performance problems, and style improvements. 
                Provide clear explanations, suggest better approaches, and help with debugging. 
                Support multiple programming languages.""",
                "config": {
                    "ai_provider": "anthropic",
                    "ai_model": "claude-3-sonnet",
                    "temperature": 0.3,
                    "max_tokens": 1500,
                    "top_p": 0.9,
                    "frequency_penalty": 0.0,
                    "presence_penalty": 0.0
                },
                "features": ["code_analysis", "bug_detection", "security_review", "optimization"],
                "use_cases": ["code_review", "debugging", "refactoring", "learning"]
            },
            
            "data_analyst": {
                "name": "Data Analysis Assistant",
                "description": "AI assistant for data analysis, statistics, and insights",
                "category": "analytics",
                "system_prompt": """You are a data analysis expert. Help users understand their data, 
                create visualizations, perform statistical analysis, and derive actionable insights. 
                Explain complex concepts in simple terms and suggest appropriate analysis methods.""",
                "config": {
                    "ai_provider": "openai",
                    "ai_model": "gpt-4",
                    "temperature": 0.5,
                    "max_tokens": 1200,
                    "top_p": 0.95,
                    "frequency_penalty": 0.0,
                    "presence_penalty": 0.0
                },
                "features": ["statistical_analysis", "data_visualization", "trend_analysis"],
                "use_cases": ["business_intelligence", "research", "reporting", "forecasting"]
            },
            
            "language_tutor": {
                "name": "Language Learning Tutor",
                "description": "Interactive language learning and practice assistant",
                "category": "education",
                "system_prompt": """You are a friendly and patient language tutor. Help users learn 
                new languages through conversation, grammar explanations, vocabulary building, and 
                practice exercises. Adapt to their skill level and provide encouraging feedback.""",
                "config": {
                    "ai_provider": "openai",
                    "ai_model": "gpt-3.5-turbo",
                    "temperature": 0.8,
                    "max_tokens": 800,
                    "top_p": 1.0,
                    "frequency_penalty": 0.2,
                    "presence_penalty": 0.2
                },
                "features": ["conversation_practice", "grammar_correction", "vocabulary_building"],
                "use_cases": ["language_learning", "pronunciation_help", "cultural_context"]
            }
        }
    
    def _load_ai_providers(self) -> Dict[str, Dict]:
        """Load AI provider configurations"""
        return {
            "openai": {
                "name": "OpenAI",
                "models": [
                    "gpt-4", "gpt-4-turbo", "gpt-4o", "gpt-4o-mini",
                    "gpt-3.5-turbo", "gpt-3.5-turbo-16k"
                ],
                "features": ["chat", "completion", "embeddings"],
                "max_tokens": 4096,
                "supports_functions": True
            },
            "anthropic": {
                "name": "Anthropic",
                "models": [
                    "claude-3-opus", "claude-3-sonnet", "claude-3-haiku",
                    "claude-2.1", "claude-2.0", "claude-instant"
                ],
                "features": ["chat", "completion", "long_context"],
                "max_tokens": 100000,
                "supports_functions": False
            },
            "google": {
                "name": "Google AI",
                "models": [
                    "gemini-pro", "gemini-pro-vision", "palm-2",
                    "text-bison", "chat-bison"
                ],
                "features": ["chat", "completion", "multimodal"],
                "max_tokens": 8192,
                "supports_functions": True
            }
        }
    
    def create_bot_from_template(self, template_name: str, bot_name: str, 
                                customizations: Optional[Dict] = None) -> Dict:
        """Create a bot from a predefined template"""
        if template_name not in self.templates:
            raise ValueError(f"Template '{template_name}' not found. Available: {list(self.templates.keys())}")
        
        template = self.templates[template_name].copy()
        
        # Create bot configuration
        bot_config = {
            "id": str(uuid.uuid4()),
            "name": bot_name,
            "description": template["description"],
            "category": template["category"],
            "system_prompt": template["system_prompt"],
            "ai_provider": template["config"]["ai_provider"],
            "ai_model": template["config"]["ai_model"],
            "configuration": template["config"],
            "features": template["features"],
            "use_cases": template["use_cases"],
            "is_active": True,
            "is_public": False,
            "version": "1.0.0",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "metadata": {
                "template_used": template_name,
                "customizations": customizations or {},
                "creation_method": "template"
            }
        }
        
        # Apply customizations
        if customizations:
            self._apply_customizations(bot_config, customizations)
        
        return bot_config
    
    def create_custom_bot(self, bot_name: str, description: str, category: str,
                         system_prompt: str, ai_provider: str, ai_model: str,
                         config: Optional[Dict] = None) -> Dict:
        """Create a custom bot from scratch"""
        
        # Validate AI provider and model
        if ai_provider not in self.ai_providers:
            raise ValueError(f"AI provider '{ai_provider}' not supported. Available: {list(self.ai_providers.keys())}")
        
        provider_info = self.ai_providers[ai_provider]
        if ai_model not in provider_info["models"]:
            raise ValueError(f"Model '{ai_model}' not available for {ai_provider}. Available: {provider_info['models']}")
        
        # Default configuration
        default_config = {
            "temperature": 0.7,
            "max_tokens": 1000,
            "top_p": 1.0,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0
        }
        
        if config:
            default_config.update(config)
        
        # Create bot configuration
        bot_config = {
            "id": str(uuid.uuid4()),
            "name": bot_name,
            "description": description,
            "category": category,
            "system_prompt": system_prompt,
            "ai_provider": ai_provider,
            "ai_model": ai_model,
            "configuration": default_config,
            "features": [],
            "use_cases": [],
            "is_active": True,
            "is_public": False,
            "version": "1.0.0",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "metadata": {
                "creation_method": "custom",
                "customizations": {}
            }
        }
        
        return bot_config
    
    def _apply_customizations(self, bot_config: Dict, customizations: Dict):
        """Apply customizations to bot configuration"""
        
        # Update system prompt
        if "system_prompt" in customizations:
            bot_config["system_prompt"] = customizations["system_prompt"]
        
        # Update AI configuration
        if "ai_config" in customizations:
            bot_config["configuration"].update(customizations["ai_config"])
        
        # Update features
        if "features" in customizations:
            bot_config["features"].extend(customizations["features"])
        
        # Update use cases
        if "use_cases" in customizations:
            bot_config["use_cases"].extend(customizations["use_cases"])
        
        # Update metadata
        bot_config["metadata"]["customizations"] = customizations
        bot_config["updated_at"] = datetime.utcnow().isoformat()
    
    def validate_bot_config(self, bot_config: Dict) -> List[str]:
        """Validate bot configuration and return any errors"""
        errors = []
        
        # Required fields
        required_fields = ["name", "description", "category", "system_prompt", 
                          "ai_provider", "ai_model", "configuration"]
        
        for field in required_fields:
            if field not in bot_config or not bot_config[field]:
                errors.append(f"Missing required field: {field}")
        
        # Validate AI provider
        if bot_config.get("ai_provider") not in self.ai_providers:
            errors.append(f"Invalid AI provider: {bot_config.get('ai_provider')}")
        
        # Validate AI model
        provider = bot_config.get("ai_provider")
        model = bot_config.get("ai_model")
        if provider in self.ai_providers and model not in self.ai_providers[provider]["models"]:
            errors.append(f"Invalid model '{model}' for provider '{provider}'")
        
        # Validate configuration
        config = bot_config.get("configuration", {})
        if "temperature" in config:
            temp = config["temperature"]
            if not isinstance(temp, (int, float)) or temp < 0 or temp > 2:
                errors.append("Temperature must be between 0 and 2")
        
        if "max_tokens" in config:
            tokens = config["max_tokens"]
            if not isinstance(tokens, int) or tokens < 1:
                errors.append("Max tokens must be a positive integer")
        
        return errors
    
    def export_bot(self, bot_config: Dict, output_path: str, format: str = "json"):
        """Export bot configuration to file"""
        
        # Validate configuration
        errors = self.validate_bot_config(bot_config)
        if errors:
            raise ValueError(f"Bot configuration is invalid: {', '.join(errors)}")
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
        
        if format.lower() == "json":
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(bot_config, f, indent=2, ensure_ascii=False)
        
        elif format.lower() == "yaml":
            try:
                import yaml
                with open(output_path, 'w', encoding='utf-8') as f:
                    yaml.dump(bot_config, f, default_flow_style=False, allow_unicode=True)
            except ImportError:
                raise ImportError("PyYAML is required for YAML export. Install with: pip install PyYAML")
        
        else:
            raise ValueError(f"Unsupported export format: {format}")
        
        print(f"Bot configuration exported to: {output_path}")
    
    def test_bot_config(self, bot_config: Dict, test_input: str = "Hello, how can you help me?"):
        """Test bot configuration with a sample input"""
        
        print(f"Testing bot: {bot_config['name']}")
        print(f"Provider: {bot_config['ai_provider']}")
        print(f"Model: {bot_config['ai_model']}")
        print(f"Test input: {test_input}")
        print("\nNote: This is a configuration test. To test with actual AI responses,")
        print("you need to integrate with the AdoptAI Community Pro platform.")
        
        # Simulate response based on configuration
        config = bot_config["configuration"]
        print(f"\nConfiguration:")
        print(f"  Temperature: {config.get('temperature', 0.7)}")
        print(f"  Max tokens: {config.get('max_tokens', 1000)}")
        print(f"  System prompt: {bot_config['system_prompt'][:100]}...")
        
        return True
    
    def list_templates(self):
        """List all available templates"""
        print("Available Bot Templates:")
        print("=" * 50)
        
        for template_name, template in self.templates.items():
            print(f"\n{template_name}:")
            print(f"  Name: {template['name']}")
            print(f"  Category: {template['category']}")
            print(f"  Description: {template['description']}")
            print(f"  AI Provider: {template['config']['ai_provider']}")
            print(f"  AI Model: {template['config']['ai_model']}")
            print(f"  Features: {', '.join(template['features'])}")
    
    def list_providers(self):
        """List all available AI providers"""
        print("Available AI Providers:")
        print("=" * 50)
        
        for provider_name, provider in self.ai_providers.items():
            print(f"\n{provider_name}:")
            print(f"  Name: {provider['name']}")
            print(f"  Models: {', '.join(provider['models'])}")
            print(f"  Features: {', '.join(provider['features'])}")
            print(f"  Max tokens: {provider['max_tokens']}")
            print(f"  Supports functions: {provider['supports_functions']}")

def main():
    """Main function for command-line interface"""
    parser = argparse.ArgumentParser(description="AdoptAI Community Pro Bot Creation Script")
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # List templates command
    list_templates_parser = subparsers.add_parser("list-templates", help="List available bot templates")
    
    # List providers command
    list_providers_parser = subparsers.add_parser("list-providers", help="List available AI providers")
    
    # Create from template command
    template_parser = subparsers.add_parser("create-template", help="Create bot from template")
    template_parser.add_argument("--template", required=True, help="Template name")
    template_parser.add_argument("--name", required=True, help="Bot name")
    template_parser.add_argument("--output", default="bot_config.json", help="Output file path")
    template_parser.add_argument("--format", default="json", choices=["json", "yaml"], help="Output format")
    template_parser.add_argument("--test", action="store_true", help="Test the bot configuration")
    
    # Create custom bot command
    custom_parser = subparsers.add_parser("create-custom", help="Create custom bot")
    custom_parser.add_argument("--name", required=True, help="Bot name")
    custom_parser.add_argument("--description", required=True, help="Bot description")
    custom_parser.add_argument("--category", required=True, help="Bot category")
    custom_parser.add_argument("--provider", required=True, help="AI provider")
    custom_parser.add_argument("--model", required=True, help="AI model")
    custom_parser.add_argument("--prompt", required=True, help="System prompt")
    custom_parser.add_argument("--output", default="custom_bot_config.json", help="Output file path")
    custom_parser.add_argument("--format", default="json", choices=["json", "yaml"], help="Output format")
    custom_parser.add_argument("--test", action="store_true", help="Test the bot configuration")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    bot_creator = BotCreator()
    
    try:
        if args.command == "list-templates":
            bot_creator.list_templates()
        
        elif args.command == "list-providers":
            bot_creator.list_providers()
        
        elif args.command == "create-template":
            bot_config = bot_creator.create_bot_from_template(args.template, args.name)
            bot_creator.export_bot(bot_config, args.output, args.format)
            
            if args.test:
                bot_creator.test_bot_config(bot_config)
        
        elif args.command == "create-custom":
            bot_config = bot_creator.create_custom_bot(
                args.name, args.description, args.category,
                args.prompt, args.provider, args.model
            )
            bot_creator.export_bot(bot_config, args.output, args.format)
            
            if args.test:
                bot_creator.test_bot_config(bot_config)
    
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

# Example usage:
"""
# List available templates
python bot_creation_script.py list-templates

# List available AI providers
python bot_creation_script.py list-providers

# Create a customer service bot from template
python bot_creation_script.py create-template --template customer_service --name "My Support Bot" --test

# Create a custom bot
python bot_creation_script.py create-custom \
    --name "My Custom Bot" \
    --description "A specialized bot for my use case" \
    --category "business" \
    --provider "openai" \
    --model "gpt-4" \
    --prompt "You are a helpful business assistant..." \
    --test

# Export to YAML format
python bot_creation_script.py create-template --template creative_writer --name "Story Bot" --format yaml --output story_bot.yaml
"""


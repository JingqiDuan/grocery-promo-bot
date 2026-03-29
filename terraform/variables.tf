variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "ap-southeast-2"
}

variable "lambda_runtime" {
  description = "Lambda runtime"
  type        = string
  default     = "python3.11"
}

variable "anthropic_api_key" {
  description = "Anthropic API key for Claude"
  type        = string
  sensitive   = true
}

variable "telegram_bot_token" {
  description = "Telegram bot token from BotFather"
  type        = string
  sensitive   = true
}

variable "telegram_admin_id" {
  description = "Telegram user ID of the bot admin"
  type        = number
}

variable "telegram_community_channel" {
  description = "Telegram community channel ID or username (e.g. @mychannel)"
  type        = string
}

variable "supabase_url" {
  description = "Supabase project URL"
  type        = string
}

variable "supabase_key" {
  description = "Supabase service role key"
  type        = string
  sensitive   = true
}

variable "cron_secret" {
  description = "Secret token for authenticating cron-job.org requests"
  type        = string
  sensitive   = true
}

locals {
  common_env_vars = {
    ANTHROPIC_API_KEY          = var.anthropic_api_key
    TELEGRAM_BOT_TOKEN         = var.telegram_bot_token
    TELEGRAM_ADMIN_ID          = tostring(var.telegram_admin_id)
    TELEGRAM_COMMUNITY_CHANNEL = var.telegram_community_channel
    SUPABASE_URL               = var.supabase_url
    SUPABASE_KEY               = var.supabase_key
    CRON_SECRET                = var.cron_secret
  }
}

resource "aws_lambda_function" "bot_handler" {
  function_name    = "grocery-bot-webhook"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = var.lambda_runtime
  handler          = "grocery_bot.handlers.bot_handler.handler"
  filename         = data.archive_file.lambda_package.output_path
  source_code_hash = data.archive_file.lambda_package.output_base64sha256
  timeout          = 30
  memory_size      = 256

  environment {
    variables = local.common_env_vars
  }
}

resource "aws_lambda_function" "reminder_handler" {
  function_name    = "grocery-bot-reminder"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = var.lambda_runtime
  handler          = "grocery_bot.handlers.reminder_handler.handler"
  filename         = data.archive_file.lambda_package.output_path
  source_code_hash = data.archive_file.lambda_package.output_base64sha256
  timeout          = 60
  memory_size      = 256

  environment {
    variables = local.common_env_vars
  }
}

resource "aws_lambda_function" "scraper_handler" {
  function_name    = "grocery-bot-scraper"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = var.lambda_runtime
  handler          = "grocery_bot.handlers.scraper_handler.handler"
  filename         = data.archive_file.lambda_package.output_path
  source_code_hash = data.archive_file.lambda_package.output_base64sha256
  timeout          = 300
  memory_size      = 512

  environment {
    variables = local.common_env_vars
  }
}

# Lambda permissions for API Gateway to invoke each function
resource "aws_lambda_permission" "bot_handler_apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.bot_handler.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.grocery_bot.execution_arn}/*/*"
}

resource "aws_lambda_permission" "reminder_handler_apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.reminder_handler.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.grocery_bot.execution_arn}/*/*"
}

resource "aws_lambda_permission" "scraper_handler_apigw" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.scraper_handler.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.grocery_bot.execution_arn}/*/*"
}

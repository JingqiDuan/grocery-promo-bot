resource "aws_apigatewayv2_api" "grocery_bot" {
  name          = "grocery-bot-api"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.grocery_bot.id
  name        = "$default"
  auto_deploy = true
}

# Integrations
resource "aws_apigatewayv2_integration" "bot_handler" {
  api_id                 = aws_apigatewayv2_api.grocery_bot.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.bot_handler.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_integration" "reminder_handler" {
  api_id                 = aws_apigatewayv2_api.grocery_bot.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.reminder_handler.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_integration" "scraper_handler" {
  api_id                 = aws_apigatewayv2_api.grocery_bot.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.scraper_handler.invoke_arn
  payload_format_version = "2.0"
}

# Routes
resource "aws_apigatewayv2_route" "webhook" {
  api_id    = aws_apigatewayv2_api.grocery_bot.id
  route_key = "POST /webhook"
  target    = "integrations/${aws_apigatewayv2_integration.bot_handler.id}"
}

resource "aws_apigatewayv2_route" "remind" {
  api_id    = aws_apigatewayv2_api.grocery_bot.id
  route_key = "GET /remind"
  target    = "integrations/${aws_apigatewayv2_integration.reminder_handler.id}"
}

resource "aws_apigatewayv2_route" "scrape" {
  api_id    = aws_apigatewayv2_api.grocery_bot.id
  route_key = "GET /scrape"
  target    = "integrations/${aws_apigatewayv2_integration.scraper_handler.id}"
}

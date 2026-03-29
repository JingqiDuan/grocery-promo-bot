output "webhook_url" {
  description = "URL to configure as the Telegram webhook (POST /webhook)"
  value       = "${aws_apigatewayv2_stage.default.invoke_url}/webhook"
}

output "remind_url" {
  description = "URL for cron-job.org to trigger expiry reminders (GET /remind?secret=...)"
  value       = "${aws_apigatewayv2_stage.default.invoke_url}/remind"
}

output "scrape_url" {
  description = "URL for cron-job.org to trigger the Coles scraper (GET /scrape?secret=...)"
  value       = "${aws_apigatewayv2_stage.default.invoke_url}/scrape"
}

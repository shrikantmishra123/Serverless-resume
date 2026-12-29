output "website_url" {
  value = "https://${aws_cloudfront_distribution.site.domain_name}"
}

output "bucket_name" {
  value = aws_s3_bucket.site.id
}

output "distribution_id" {
  value = aws_cloudfront_distribution.site.id
}

output "github_role_arn" {
  value = aws_iam_role.github.arn
}

output "lambda_function_name" {
  value = aws_lambda_function.counter.function_name
}
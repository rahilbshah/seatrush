data "aws_iam_policy_document" "service_trust_policy" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy_attachment" "ssm_core" {
  role       = aws_iam_role.ec2.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "ec2" {
  name = "seatrush-dev-ec2"
  role = aws_iam_role.ec2.name
}

resource "aws_iam_role" "ec2" {
  assume_role_policy = data.aws_iam_policy_document.service_trust_policy.json
  name               = "seatrush-ssm-ec2"
}

data "aws_ecr_repository" "backend" {
  name = "seatrush/backend"
}

data "aws_iam_policy_document" "service_permission_policy" {
  statement {
    sid       = "EcrLogin"
    effect    = "Allow"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }
  statement {
    sid    = "PullFromBackendRepo"
    effect = "Allow"
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:GetDownloadUrlForLayer",
      "ecr:BatchGetImage",
    ]
    resources = [data.aws_ecr_repository.backend.arn]
  }

}

resource "aws_iam_policy" "ecr_pull" {
  name        = "seatrush-dev-ec2-ecr-pull"
  description = "Pull images from the seatrush/backend ECR repo"
  policy      = data.aws_iam_policy_document.service_permission_policy.json
}

resource "aws_iam_role_policy_attachment" "ecr_pull" {
  role       = aws_iam_role.ec2.name
  policy_arn = aws_iam_policy.ecr_pull.arn
}



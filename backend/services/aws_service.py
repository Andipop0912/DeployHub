import boto3
from config import Config

print("===== NEW AWS SERVICE LOADED =====")

# boto3 automatically uses credentials from:
# - AWS CLI (aws configure)
# - Environment variables
# - IAM Roles (EC2/ECS/Lambda)

ec2 = boto3.client(
    "ec2",
    region_name=Config.AWS_REGION
)


def launch_instance():
    print("===== RUN_INSTANCES CALLED =====")

    response = ec2.run_instances(
        ImageId=Config.AMI_ID,
        InstanceType="t2.micro",
        KeyName=Config.KEY_PAIR,
        SecurityGroupIds=[Config.SECURITY_GROUP_ID],
        SubnetId=Config.SUBNET_ID,
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[
            {
                "ResourceType": "instance",
                "Tags": [
                    {
                        "Key": "Name",
                        "Value": "DeployHub-Instance"
                    }
                ]
            }
        ]
    )

    print(response)

    instance_id = response["Instances"][0]["InstanceId"]

    print(f"Created EC2 Instance: {instance_id}")

    waiter = ec2.get_waiter("instance_running")
    waiter.wait(InstanceIds=[instance_id])

    response = ec2.describe_instances(
        InstanceIds=[instance_id]
    )

    instance = response["Reservations"][0]["Instances"][0]

    return {
        "success": True,
        "instance_id": instance["InstanceId"],
        "public_ip": instance.get("PublicIpAddress"),
    }
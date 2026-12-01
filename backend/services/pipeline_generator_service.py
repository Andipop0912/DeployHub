from app.models.application import Application
from app.models.deployment import Deployment
from app.models.build_configuration import BuildConfiguration
from services.nginx_configuration_service import NginxConfigurationService

class PipelineGeneratorService:
    """
    Generates Declarative Groovy Jenkins Pipelines (Jenkinsfiles) dynamically
    based on the application's configuration and deployment metadata.
    """

    @staticmethod
    def generate(app: Application, build_config: BuildConfiguration, deployment: Deployment) -> str:
        """
        Creates the Jenkinsfile string.
        """
        
        # Determine paths and commands
        dockerfile_path = build_config.dockerfile_path or "Dockerfile"
        root_dir = build_config.root_directory or "."
        
        # Safe names
        image_name = deployment.docker_image
        container_name = deployment.container_name
        port = deployment.container_port
        
        # Nginx command injection
        nginx_command = NginxConfigurationService.generate_pipeline_shell_command(app.slug, port)
        
        pipeline = f"""pipeline {{
    agent any
    
    stages {{
        stage('Checkout') {{
            steps {{
                echo 'Checking out repository...'
                git branch: '{app.default_branch}', url: '{app.repository_url}'
            }}
        }}
        
        stage('Build Image') {{
            steps {{
                dir('{root_dir}') {{
                    echo 'Building Docker Image: {image_name}'
                    sh 'docker build -t {image_name} -f {dockerfile_path} .'
                }}
            }}
        }}
        
        stage('Deploy Container') {{
            steps {{
                echo 'Stopping existing container if running...'
                sh 'docker stop {container_name} || true'
                sh 'docker rm {container_name} || true'
                
                echo 'Starting new container...'
                sh 'docker run -d --name {container_name} -p {port}:80 {image_name}'
            }}
        }}
        
        stage('Configure Nginx Proxy') {{
            steps {{
                echo 'Configuring Nginx Reverse Proxy...'
                sh '''
{nginx_command}
'''
            }}
        }}
        
        stage('Verify Health') {{
            steps {{
                echo 'Verifying container is running...'
                sh 'docker ps | grep {container_name}'
                
                echo 'Verifying HTTP response...'
                sh 'curl -s -o /dev/null -w "%{{http_code}}" http://localhost:{port} | grep "200\\|404\\|301"'
            }}
        }}
    }}
    
    post {{
        always {{
            echo 'Deployment Pipeline Completed.'
        }}
        success {{
            echo 'Deployment SUCCESS.'
        }}
        failure {{
            echo 'Deployment FAILED.'
        }}
    }}
}}
"""
        return pipeline.strip()

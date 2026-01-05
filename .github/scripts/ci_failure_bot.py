#!/usr/bin/env python3
"""
CI Failure Bot for OpenWISP Utils

Automatically responds to CI failures with helpful suggestions and links.
Handles QA check failures, test failures, and commit message issues.
"""

import os
import re
import sys
from github import Github


class CIFailureBot:
    def __init__(self):
        self.github_token = os.environ.get('GITHUB_TOKEN')
        self.workflow_run_id = os.environ.get('WORKFLOW_RUN_ID')
        self.repository_name = os.environ.get('REPOSITORY')
        self.pr_number = os.environ.get('PR_NUMBER')
        
        if not all([self.github_token, self.workflow_run_id, self.repository_name]):
            print("Missing required environment variables")
            sys.exit(1)
            
        self.github = Github(self.github_token)
        self.repo = self.github.get_repo(self.repository_name)
        
    def get_workflow_logs(self):
        """Fetch workflow run logs to analyze failures."""
        try:
            workflow_run = self.repo.get_workflow_run(int(self.workflow_run_id))
            jobs = workflow_run.jobs()
            
            all_logs = []
            for job in jobs:
                if job.conclusion == 'failure':
                    # Get job logs (GitHub API limitation - we'll work with job steps)
                    for step in job.steps:
                        if step.conclusion == 'failure':
                            all_logs.append({
                                'job_name': job.name,
                                'step_name': step.name,
                                'step_number': step.number
                            })
            return all_logs
        except Exception as e:
            print(f"Error fetching workflow logs: {e}")
            return []
    
    def analyze_failure_type(self, logs):
        """Analyze logs to determine failure type and generate appropriate response."""
        failure_types = []
        
        for log_entry in logs:
            step_name = log_entry['step_name'].lower()
            
            if 'qa checks' in step_name:
                failure_types.append('qa_checks')
            elif 'tests' in step_name:
                failure_types.append('tests')
            elif any(keyword in step_name for keyword in ['install', 'dependencies', 'setup']):
                failure_types.append('setup')
        
        return list(set(failure_types))  # Remove duplicates
    
    def generate_qa_response(self):
        """Generate response for QA check failures."""
        return """
## 🔧 QA Checks Failed

It looks like the QA checks didn't pass. Here's how to fix common issues:

### Code Quality Issues
Run the following command to automatically fix most formatting issues:
```bash
openwisp-qa-format
```

### Common QA Problems:
- **flake8 errors**: Code style violations (line length, imports, etc.)
- **black formatting**: Code formatting issues
- **isort errors**: Import sorting problems

### Fix Process:
1. Run `openwisp-qa-format` in your project directory
2. Review and commit the changes
3. Push the updated code

### Need Help?
- 📖 [Contributing Guidelines](https://openwisp.io/docs/dev/developer/contributing.html)
- 🔍 Check the CI logs above for specific error details

The QA checks ensure code consistency across the OpenWISP project. Thanks for your contribution! 🚀
"""

    def generate_test_response(self):
        """Generate response for test failures."""
        return """
## 🧪 Tests Failed

Some tests didn't pass. Here's how to investigate and fix:

### Local Testing:
```bash
./runtests
```

### Common Test Issues:
- **Import errors**: Missing dependencies or incorrect imports
- **Logic errors**: Code changes broke existing functionality
- **Environment issues**: Missing test dependencies

### Debugging Steps:
1. Run tests locally to see detailed error messages
2. Check if your changes affected existing functionality
3. Ensure all imports and dependencies are correct
4. Review the test output in the CI logs above

### Need Help?
- 📖 [Testing Documentation](https://openwisp.io/docs/dev/developer/contributing.html)
- 🔍 Check the detailed test output in the CI logs

Tests help ensure OpenWISP remains stable and reliable. Thanks for your patience! 🔬
"""

    def generate_setup_response(self):
        """Generate response for setup/dependency failures."""
        return """
## ⚙️ Setup/Dependencies Failed

There was an issue installing dependencies or setting up the environment.

### Common Causes:
- **Dependency conflicts**: Version incompatibilities
- **Missing system packages**: Required system-level dependencies
- **Network issues**: Temporary download problems

### What to do:
1. Check if you added any new dependencies
2. Ensure `requirements-test.txt` is properly updated
3. Verify compatibility with supported Python/Django versions

### Supported Versions:
- Python: 3.10, 3.11, 3.12, 3.13
- Django: 4.2, 5.0, 5.1, 5.2

The CI will automatically retry, or you can push a small update to trigger a rebuild.

### Need Help?
- 📖 [Setup Documentation](https://openwisp.io/docs/dev/developer/contributing.html)

Thanks for your contribution! 🛠️
"""

    def generate_commit_message_response(self, commit_message):
        """Generate response for commit message format issues."""
        # Extract module/component from file changes or use generic
        suggested_format = "[module] Your descriptive commit message #524"
        
        return f"""
## 📝 Commit Message Format

Your commit message doesn't follow the OpenWISP format. Here's how to fix it:

### Current message:
```
{commit_message}
```

### Required format:
```
{suggested_format}
```

### Format Rules:
- Start with `[module]` or `[component]` in brackets
- Use descriptive message explaining what changed
- End with `#issue-number` if fixing an issue
- Keep it concise but informative

### Examples:
- `[admin] Fixed VPN context in preview #57`
- `[releaser] Add support for non-Python modules #522`
- `[tests] Updated selenium test for new UI #123`

### Need Help?
- 📖 [Commit Message Guidelines](https://openwisp.io/docs/dev/developer/contributing.html#commit-message-style-guidelines)

Thanks for following our conventions! 📋
"""

    def post_comment(self, message):
        """Post comment to the PR."""
        if not self.pr_number:
            print("No PR number available, skipping comment")
            return
            
        try:
            pr = self.repo.get_pull(int(self.pr_number))
            
            # Get PR author for mention
            author = pr.user.login
            
            # Create comment with mention
            comment_body = f"Hi @{author}! 👋\n\n{message}"
            
            pr.create_issue_comment(comment_body)
            print(f"Posted comment to PR #{self.pr_number}")
            
        except Exception as e:
            print(f"Error posting comment: {e}")

    def run(self):
        """Main bot execution."""
        print("🤖 CI Failure Bot starting...")
        
        # Get workflow logs
        logs = self.get_workflow_logs()
        if not logs:
            print("No failure logs found or unable to fetch logs")
            return
        
        # Analyze failure types
        failure_types = self.analyze_failure_type(logs)
        print(f"Detected failure types: {failure_types}")
        
        # Generate appropriate response
        responses = []
        
        if 'qa_checks' in failure_types:
            responses.append(self.generate_qa_response())
        
        if 'tests' in failure_types:
            responses.append(self.generate_test_response())
            
        if 'setup' in failure_types:
            responses.append(self.generate_setup_response())
        
        # If no specific failure type detected, provide general help
        if not responses:
            responses.append("""
## 🔍 CI Build Failed

The CI build failed, but I couldn't determine the specific cause. Please check the logs above for details.

### General Troubleshooting:
1. **QA Issues**: Run `openwisp-qa-format` to fix code style
2. **Test Issues**: Run `./runtests` locally to debug
3. **Setup Issues**: Check dependencies and Python/Django versions

### Need Help?
- 📖 [Contributing Guidelines](https://openwisp.io/docs/dev/developer/contributing.html)
- 💬 [Community Chat](https://gitter.im/openwisp/general)

Thanks for your contribution! The maintainers will help resolve any issues. 🚀
""")
        
        # Combine responses and post comment
        final_message = "\n\n---\n\n".join(responses)
        self.post_comment(final_message)
        
        print("✅ CI Failure Bot completed")


if __name__ == "__main__":
    bot = CIFailureBot()
    bot.run()
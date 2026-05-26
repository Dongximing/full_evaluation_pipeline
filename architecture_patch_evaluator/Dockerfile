FROM node:22-slim

RUN apt-get update && apt-get install -y python3 python3-pip python3-venv git && rm -rf /var/lib/apt/lists/*

RUN npm install -g @anthropic-ai/claude-code

COPY requirements-container.txt /app/requirements.txt
RUN pip3 install --break-system-packages -r /app/requirements.txt

COPY run.py /app/run.py
COPY skills/patch-evaluation-v11/SKILL.md /app/.claude/skills/patch-evaluation-v11/SKILL.md

RUN mkdir -p /tmp/.claude && echo '{"model": "opus", "skipDangerousModePermissionPrompt": true}' > /tmp/.claude/settings.json
# RUN mkdir -p /tmp/.claude && echo '{"model": "sonnet", "skipDangerousModePermissionPrompt": true}' > /tmp/.claude/settings.json

RUN cp -r /app/.claude/skills /tmp/.claude/skills
RUN chmod -R 777 /tmp/.claude

ENV PYTHONUNBUFFERED=1
ENV HOME=/tmp
ENV GIT_CONFIG_COUNT=1
ENV GIT_CONFIG_KEY_0=safe.directory
ENV GIT_CONFIG_VALUE_0=*
ENV GIT_TERMINAL_PROMPT=0

WORKDIR /app

ENTRYPOINT ["python3", "run.py"]

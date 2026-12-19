
FROM public.ecr.aws/lambda/python:3.12

WORKDIR ${LAMBDA_TASK_ROOT}

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY processor.py .
COPY classifier.py .
COPY lambda_function.py .
COPY ml/ ./ml/

CMD ["lambda_function.handler"]

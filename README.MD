# mini-rag

This is min implemention of the RAG model for Q/A

## Requriments

- python 3.8 or later 

#### Install python using Miniconda
1) Download and install Miniconda from [here](https://www.anaconda.com/docs/getting-started/miniconda/main#quick-command-line-install)
2) Create a new environment using the following command:
```bash
$ conda create -n mini-rag python=3.8
```
3) Activate the environment:
```bash
$ conda activate mini-rag
```

### (Optional) Setup you command line interface for better readability
```bash
export PS1="\[\033[01;32m\]\u@\h:\w\n\[\033[00m\]\$ "
```
## Installation

### Install the required packages
```bash
$ pip install -r requirements.txt
```
### Setup the environment variables
```bash
$ cp .env.example .env
```

Set your environment variables in the .env file. Like OPENAI_API_KEY value.

### Run the FastAPI server
```bash
$ uvicorn src.main:app --reload --host 0.0.0.0 --port 5000
```
### POSTMAN Collection
 download it here


### Run Server
```bash
cd docker
docker compose up -d
```

### Run Docker Compose Services
```bash
$ cd docker
$ cp .env.example .env
```
- update .env with your credentials


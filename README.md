# 🚀 Advanced RAG Chatbot for Internal Knowledge Base  

An intelligent chatbot that helps development teams avoid redundant errors by retrieving precise answers from a problem/solution knowledge base. Powered by **LLaMA 3**, **LangGraph**, and **hybrid search**.  

<img width="1867" height="800" alt="2" src="https://github.com/user-attachments/assets/7863fa03-d7e4-4c29-aa7b-4bf612d862a5" />
<img width="1182" height="792" alt="1" src="https://github.com/user-attachments/assets/5ddf94c4-159c-47c5-9dcf-33a59926e16d" />

## 🔑 Key Features  
- Angular-based chat interface
- JSON knowledge base with full CRUD management  
- Hybrid search (FAISS + BM25)  
- Conditional generation with LLaMA 3 via Groq API  
- Automatic index updates  

## 🛠️ Tech Stack  
- **Frontend**: Angular 17+  
- **Backend**: Flask (Python 3.10+)  
- **AI/NLP**: LangGraph, LLaMA 3, FAISS, BM25  

## ⚙️ Installation  

### Backend  
```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO/backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
echo GROQ_API_KEY="YOUR_KEY" > .env
python app.py

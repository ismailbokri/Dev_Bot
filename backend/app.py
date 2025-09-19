import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
from typing import List, Dict, Any
from langchain_core.documents import Document

from langchain_community.document_loaders import JSONLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from rank_bm25 import BM25Okapi

from langgraph.graph import StateGraph, END
from typing import TypedDict, List

app = Flask(__name__)
CORS(app) 

db_path = './folder/data.json'
documents = []
vector_store = None
retriever = None
bm25_index = None
tokenized_corpus = []

# --- Modèles d'Embedding et LLM ---
embedding_model = HuggingFaceBgeEmbeddings(model_name="BAAI/bge-m3")

llm = ChatGroq(
    temperature=0,
    model_name="llama-3.3-70b-versatile",
    groq_api_key="" 
)


def load_and_index_data():
    """Charge les données depuis le JSON et (ré)indexe pour la recherche sémantique et BM25."""
    global documents, vector_store, retriever, bm25_index, tokenized_corpus

    try:
        with open(db_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = []
    
    docs_to_process = []
    for i, item in enumerate(data):
        content = f"Probleme: {item['Probleme']}\nSolution: {item['Solution']}"
        docs_to_process.append({"doc": content, "metadata": {"id": item.get('id', i)}})

    documents = [
        Document(page_content=d['doc'], metadata=d['metadata'])
        for d in docs_to_process
    ]
    
    if not documents:
        print("La base de connaissances est vide. Indexation annulée.")
        return

    vector_store = FAISS.from_documents(documents, embedding_model)
    retriever = vector_store.as_retriever(search_kwargs={'k': 1})

    corpus = [doc.page_content for doc in documents]
    tokenized_corpus = [doc.split(" ") for doc in corpus]
    bm25_index = BM25Okapi(tokenized_corpus)
    
    print("Base de connaissances chargée et indexée avec succès.")

# --- Pipeline RAG avec LangGraph ---

class GraphState(TypedDict):
    """Représente l'état de notre graphe."""
    question: str
    documents: List[str]
    generation: str
    chat_history: List[str]

def rewrite_query(state):
    """Réécrit la question de l'utilisateur pour la rendre autonome en utilisant l'historique."""
    print("---ÉTAPE : RÉÉCRITURE DE LA QUESTION---")
    question = state["question"]
    chat_history = state.get("chat_history", [])

    if not chat_history:
        # Si pas d'historique, la question est déjà autonome
        return state

    prompt_template = """
    Étant donné un historique de conversation et une question de suivi, reformule la question de suivi pour en faire une question autonome.
    Si la question de suivi est déjà autonome, retourne-la telle quelle.

    Historique de la conversation:
    {chat_history}

    Question de suivi: {question}

    Question autonome:
    """
    prompt = PromptTemplate(template=prompt_template, input_variables=["chat_history", "question"])
    
    rewrite_chain = prompt | llm
    
    history_str = "\n".join(chat_history)
    
    rewritten_question = rewrite_chain.invoke({
        "chat_history": history_str, 
        "question": question
    }).content
    
    print(f"Question réécrite : {rewritten_question}")
    # Met à jour la question dans l'état pour la prochaine étape
    state["question"] = rewritten_question
    return state


def retrieve_docs(state):
    """Récupère les documents en utilisant une recherche hybride."""
    print("---ÉTAPE : RÉCUPÉRATION DES DOCUMENTS---")
    # La question a déjà été réécrite par le nœud précédent
    question = state["question"]
    
    semantic_docs = retriever.get_relevant_documents(question)
    
    tokenized_query = question.split(" ")
    bm25_scores = bm25_index.get_scores(tokenized_query)
    top_n_indices = np.argsort(bm25_scores)[::-1][:5]
    bm25_docs = [documents[i] for i in top_n_indices if bm25_scores[i] > 0]

    final_docs_map = {doc.metadata['id']: doc for doc in semantic_docs}
    for doc in bm25_docs:
        final_docs_map[doc.metadata['id']] = doc
        
    final_docs = list(final_docs_map.values())
    
    print(f"Documents récupérés : {len(final_docs)}")
    state["documents"] = [doc.page_content for doc in final_docs]
    return state


def generate_answer(state):
    """Génère une réponse en utilisant le LLM avec les documents récupérés et l'historique."""
    print("---ÉTAPE : GÉNÉRATION DE LA RÉPONSE---")
    question = state["question"]
    docs = state["documents"]
    chat_history = state.get("chat_history", [])
    
    prompt_template = """
    Vous êtes un assistant expert qui répond aux questions techniques de développeurs.
    Utilisez principalement les informations fournies dans le 'Contexte Pertinent' pour construire votre réponse à la 'Dernière Question'.
    Vous pouvez compléter avec vos connaissances générales si le contexte est incomplet, mais restez focalisé sur les informations extraites de la base de connaissances.
    Prenez en compte l'historique de la conversation pour une réponse plus naturelle.
    Si le contexte est vide ou inutile, signalez poliment que vous répondez avec vos connaissances générales.

    Historique de la conversation:
    {chat_history}

    Contexte Pertinent (extrait de la base de connaissances):
    {context}

    Dernière Question :
    {question}

    Réponse :
    """

    prompt = PromptTemplate(template=prompt_template, input_variables=["chat_history", "context", "question"])
    
    rag_chain = prompt | llm
    
    context_str = "\n\n---\n\n".join(docs)
    history_str = "\n".join(chat_history)
    
    generation = rag_chain.invoke({
        "context": context_str, 
        "question": question,
        "chat_history": history_str
    }).content
    state["generation"] = generation
    return state


# --- MISE À JOUR DE LA DÉFINITION DU GRAPHE ---
workflow = StateGraph(GraphState)

# Ajout des nœuds
workflow.add_node("rewrite_query", rewrite_query) 
workflow.add_node("retrieve", retrieve_docs)
workflow.add_node("generate", generate_answer)

workflow.set_entry_point("rewrite_query") 
workflow.add_edge("rewrite_query", "retrieve") 
workflow.add_edge("retrieve", "generate")
workflow.add_edge("generate", END)

# Compilation du graphe
rag_app = workflow.compile()




@app.route('/api/chat', methods=['POST'])
def chat():
    """Point d'entrée pour les requêtes du chatbot, accepte maintenant un historique."""
    data = request.json
    query = data.get('query')
    # Récupère l'historique, ou une liste vide si non fourni
    history = data.get('history', []) 
    
    if not query:
        return jsonify({'error': 'Query is missing'}), 400

    # L'input du graphe inclut maintenant l'historique
    inputs = {"question": query, "chat_history": history}
    result = rag_app.invoke(inputs)
    
    return jsonify({'answer': result['generation']})


@app.route('/api/problems', methods=['GET'])
def get_problems():
    """Retourne la liste complète des Problemes/solutions."""
    try:
        with open(db_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except FileNotFoundError:
        return jsonify([])

@app.route('/api/problems', methods=['POST'])
def add_problem():
    """Ajoute un nouveau Probleme/solution."""
    data = request.json
    if not data or 'Probleme' not in data or 'Solution' not in data:
        return jsonify({'error': 'Invalid data'}), 400

    try:
        with open(db_path, 'r+', encoding='utf-8') as f:
            db_data = json.load(f)
            new_id = max([item.get('id', 0) for item in db_data]) + 1 if db_data else 0
            data['id'] = new_id
            db_data.append(data)
            f.seek(0)
            json.dump(db_data, f, indent=2, ensure_ascii=False)
            f.truncate()
    except (FileNotFoundError, json.JSONDecodeError):
        data['id'] = 0
        with open(db_path, 'w', encoding='utf-8') as f:
            json.dump([data], f, indent=2, ensure_ascii=False)
    
    load_and_index_data() # Mise à jour des embeddings
    return jsonify(data), 201

@app.route('/api/problems/<int:doc_id>', methods=['PUT'])
def update_problem(doc_id):
    """Met à jour un Probleme/solution existant."""
    update_data = request.json
    db_data = []
    updated = False
    with open(db_path, 'r+', encoding='utf-8') as f:
        db_data = json.load(f)
        for item in db_data:
            if item.get('id') == doc_id:
                item['Probleme'] = update_data.get('Probleme', item['Probleme'])
                item['Solution'] = update_data.get('Solution', item['Solution'])
                updated = True
                break
        if updated:
            f.seek(0)
            json.dump(db_data, f, indent=2, ensure_ascii=False)
            f.truncate()
            load_and_index_data() # Mise à jour
            return jsonify(update_data)
    return jsonify({'error': 'Document not found'}), 404

@app.route('/api/problems/<int:doc_id>', methods=['DELETE'])
def delete_problem(doc_id):
    """Supprime un Probleme/solution."""
    db_data = []
    deleted = False
    with open(db_path, 'r+', encoding='utf-8') as f:
        db_data = json.load(f)
        initial_len = len(db_data)
        db_data = [item for item in db_data if item.get('id') != doc_id]
        if len(db_data) < initial_len:
            deleted = True
            f.seek(0)
            json.dump(db_data, f, indent=2, ensure_ascii=False)
            f.truncate()
            load_and_index_data() # Mise à jour
            return jsonify({'success': True})
    return jsonify({'error': 'Document not found'}), 404


if __name__ == '__main__':
    load_and_index_data()
    app.run(host='0.0.0.0', port=5000, debug=True)
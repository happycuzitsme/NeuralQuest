import os
import sys
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_huggingface import HuggingFacePipeline
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from langchain_core.prompts import PromptTemplate
from langchain_classic.chains import RetrievalQA

# Global caching variables for reuse in FastAPI
_embeddings = None
_vectorstore = None
_llm = None
_llm_type = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        print("Loading local embeddings model (all-MiniLM-L6-v2)...")
        _embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"}
        )
    return _embeddings

def get_vectorstore():
    global _vectorstore
    embeddings = get_embeddings()
    
    chroma_host = os.environ.get("CHROMA_HOST")
    chroma_port = os.environ.get("CHROMA_PORT", "8000")
    
    if chroma_host:
        import chromadb
        print(f"Connecting to remote ChromaDB client at {chroma_host}:{chroma_port}...")
        client = chromadb.HttpClient(host=chroma_host, port=int(chroma_port))
        _vectorstore = Chroma(
            client=client,
            collection_name="syllabus_collection",
            embedding_function=embeddings
        )
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        persist_dir = os.path.join(script_dir, "chroma_db")
        print(f"Loading local ChromaDB from '{persist_dir}'...")
        _vectorstore = Chroma(
            persist_directory=persist_dir,
            embedding_function=embeddings,
            collection_name="syllabus_collection"
        )
    return _vectorstore

def get_llm():
    global _llm, _llm_type
    if _llm is not None:
        return _llm, _llm_type
        
    ollama_host = os.environ.get("OLLAMA_HOST")
    if ollama_host:
        print(f"Initializing Ollama LLM with base_url={ollama_host}...")
        try:
            from langchain_community.llms import Ollama
            model_name = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
            # Connect to Ollama
            _llm = Ollama(base_url=ollama_host, model=model_name, temperature=0.7)
            _llm_type = "ollama"
            print(f"Successfully configured Ollama LLM using model '{model_name}'.")
            return _llm, _llm_type
        except Exception as e:
            print(f"Failed to initialize Ollama: {e}. Falling back to local HuggingFace...")

    # Fallback to local HF pipeline
    print("Initializing local HuggingFace LLM (Qwen/Qwen2.5-0.5B-Instruct)...")
    print("Note: If the model is not already cached, it will be downloaded (~950MB).")
    
    model_id = "Qwen/Qwen2.5-0.5B-Instruct"
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        device_map="auto",
        torch_dtype="auto"
    )
    
    pipe = pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=512,
        temperature=0.7,
        do_sample=True
    )
    
    _llm = HuggingFacePipeline(pipeline=pipe)
    _llm_type = "huggingface"
    return _llm, _llm_type

def generate_quiz(query: str):
    llm, llm_type = get_llm()
    vectorstore = get_vectorstore()
    
    # Setup custom prompt template
    prompt_template = """You are a Socratic Tutor NPC inside a game. Based ONLY on the provided context, generate ONE multiple-choice question and ONE short-answer question suitable for a university exam. Provide the correct answers clearly.

Context: {context}

Question: {question}

Answer:"""

    prompt = PromptTemplate(
        template=prompt_template,
        input_variables=["context", "question"]
    )
    
    # Create the RetrievalQA chain
    print(f"Setting up Socratic Tutor QA chain (LLM: {llm_type})...")
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vectorstore.as_retriever(search_kwargs={"k": 2}),
        chain_type_kwargs={"prompt": prompt}
    )
    
    print(f"Querying the brain: '{query}'")
    response = qa_chain.invoke({"query": query})
    
    # Handle response types (invoke returns dict with 'result')
    if isinstance(response, dict):
        return response.get("result", str(response))
    return str(response)

def main():
    default_query = "Generate a quiz about Stacks and Queues."
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = default_query
        
    print(f"\nQuerying the brain: '{query}'")
    print("-" * 50)
    
    result = generate_quiz(query)
    
    print("\nGenerated Quiz Questions:")
    print("-" * 50)
    print(result)
    print("-" * 50)

if __name__ == "__main__":
    main()

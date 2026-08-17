import os
import glob
import shutil
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
import chromadb

def run_ingestion():
    # 1. Define Directories and Config
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_dir = os.path.join(script_dir, "syllabus_data")
    persist_dir = os.path.join(script_dir, "chroma_db")
    
    # Get environment variables for remote ChromaDB service
    chroma_host = os.environ.get("CHROMA_HOST")
    chroma_port = os.environ.get("CHROMA_PORT", "8000")
    
    if not os.path.exists(source_dir):
        print(f"Creating syllabus directory at {source_dir}...")
        os.makedirs(source_dir, exist_ok=True)

    # Get all PDF paths
    pdf_files = glob.glob(os.path.join(source_dir, "*.pdf"))
    if not pdf_files:
        print(f"Warning: No PDF files found in {source_dir}")
        return 0, "No PDF files found to ingest."
        
    print(f"Found {len(pdf_files)} PDF files to ingest.")
    
    # 2. Load all PDF documents
    documents = []
    for pdf_path in pdf_files:
        print(f"Loading {pdf_path}...")
        try:
            loader = PyPDFLoader(pdf_path)
            documents.extend(loader.load())
        except Exception as e:
            print(f"Error loading {pdf_path}: {e}")
        
    if not documents:
        return 0, "No documents could be loaded from the PDFs."
        
    print(f"Loaded {len(documents)} pages in total.")
    
    # 3. Split the text into manageable chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Split documents into {len(chunks)} chunks.")
    
    # 4. Initialize HuggingFace Embeddings model (runs locally)
    print("Initializing HuggingFaceEmbeddings (all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"}
    )
    
    # 5. Store embeddings in ChromaDB
    if chroma_host:
        print(f"Connecting to remote ChromaDB at {chroma_host}:{chroma_port}...")
        # For remote server, we use chromadb client
        client = chromadb.HttpClient(host=chroma_host, port=int(chroma_port))
        
        # Reset collection if exists to avoid duplicates
        try:
            client.delete_collection("syllabus_collection")
            print("Deleted existing remote collection syllabus_collection.")
        except Exception:
            pass
            
        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            client=client,
            collection_name="syllabus_collection"
        )
        print("Successfully ingested and sent embeddings to remote ChromaDB.")
    else:
        print(f"Writing embeddings to local ChromaDB vector store at {persist_dir}...")
        # Clean existing local database if any to prevent duplicate ingestion
        if os.path.exists(persist_dir):
            print(f"Cleaning existing local database at {persist_dir}...")
            try:
                shutil.rmtree(persist_dir)
            except Exception as e:
                print(f"Error cleaning {persist_dir}: {e}")
            
        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=persist_dir,
            collection_name="syllabus_collection"
        )
        if hasattr(vectorstore, "persist"):
            vectorstore.persist()
        print(f"Successfully ingested and persisted embeddings to {persist_dir}")

    return len(documents), f"Successfully ingested {len(documents)} pages into ChromaDB."

if __name__ == "__main__":
    pages, msg = run_ingestion()
    print(msg)

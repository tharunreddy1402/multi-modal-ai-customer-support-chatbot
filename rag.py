
from pathlib import Path
import hashlib

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings


class KnowledgeBase:

    def __init__(self):

        base_dir = Path(__file__).resolve().parent

        self.documents_dir = base_dir / "knowledge_base"
        self.database_dir = base_dir / "chroma_db"

        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        # Create separate vector collections
        self.collections = {
            "faq": self.create_collection("customer_faq"),
            "products": self.create_collection("product_docs"),
            "policies": self.create_collection("support_policies")
        }

        self.load_documents()

    def create_collection(self, collection_name):

        return Chroma(
            collection_name=collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.database_dir)
        )

    def load_documents(self):

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50
        )

        for category, vectorstore in self.collections.items():

            folder = self.documents_dir / category

            if not folder.exists():
                raise FileNotFoundError(
                    f"Missing knowledge folder: {folder}"
                )

            documents = []

            for file_path in folder.glob("*.txt"):

                text = file_path.read_text(encoding="utf-8")

                if text.strip():
                    documents.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": file_path.name,
                                "category": category
                            }
                        )
                    )

            if not documents:
                raise ValueError(
                    f"No documents found in {folder}"
                )

            chunks = splitter.split_documents(documents)

            chunk_ids = []

            for index, chunk in enumerate(chunks):

                unique_text = (
                    chunk.metadata["source"]
                    + str(index)
                    + chunk.page_content
                )

                chunk_id = hashlib.sha256(
                    unique_text.encode("utf-8")
                ).hexdigest()

                chunk_ids.append(chunk_id)

            # Update existing IDs rather than adding duplicates
            vectorstore.add_documents(
                documents=chunks,
                ids=chunk_ids
            )

            print(
                f"{category}: {len(chunks)} chunks indexed"
            )

    def search(self, query, category="faq", k=3):

        if category not in self.collections:
            raise ValueError(
                f"Unknown knowledge category: {category}"
            )

        return self.collections[category].similarity_search(
            query,
            k=k
        )

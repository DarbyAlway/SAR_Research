from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import chromadb
from ollama import Client
from typing import List
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pyngrok import ngrok
from dotenv import set_key

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (fine for local dev)
    allow_credentials=True,
    allow_methods=["*"],  # Allows POST, OPTIONS, GET, etc.
    allow_headers=["*"],  # Allows all headers
)
# --- 初期設定 ---
EMBED_MODEL = "qwen3-embedding:4b"
CHAT_MODEL = "qwen3:1.7b"
# ローカルのOllamaサーバーに接続
ollama_client = Client(host='http://localhost:11434')
# ChromaDBの初期化
db = chromadb.PersistentClient(path="./university_db")
collection = db.get_collection(name="jp_university_faq")

# リクエストボディの定義
class QueryRequest(BaseModel):
    query: str

# レスポンスボディの定義
class QueryResponse(BaseModel):
    answer: str
    source_urls: List[str]

@app.get("/")
async def read_index():
    return FileResponse('index.html')

@app.post("/ask", response_model=QueryResponse)
async def generate_university_response(request: QueryRequest):
    query_text = request.query
    
    try:
        # 1. RETRIEVAL (検索)
        query_embed = ollama_client.embed(model=EMBED_MODEL, input=query_text)['embeddings'][0]
        results = collection.query(query_embeddings=[query_embed], n_results=3)
        
        if not results['documents'][0]:
            return QueryResponse(answer="申し訳ありませんが、関連する資料が見つかりませんでした。", source_urls=[])

        # 2. CONTEXTの整形
        labeled_context = ""
        url_map = {}
        
        for i in range(len(results['documents'][0])):
            source_id = i + 1
            content = results['documents'][0][i]
            url = results['metadatas'][0][i]['url']
            
            labeled_context += f"--- [資料 ID: {source_id}] ---\n{content}\n\n"
            url_map[source_id] = url
        
        # 3. プロンプト作成
        prompt = f"""
        あなたは武蔵野大学の事務局アシスタントです。
        以下の【参考資料】のみを使用して回答してください。
        回答の最後に、参考にした資料のIDを「出典: [ID]」という形式で必ず明記してください。

        【参考資料】:
        {labeled_context}

        【ユーザーの質問】:
        {query_text}
        """

        # 4. 生成 (GENERATION)
        response = ollama_client.chat(model=CHAT_MODEL, messages=[
            {'role': 'system', 'content': '正確な資料IDを引用して回答してください。'},
            {'role': 'user', 'content': prompt}
        ])

        answer = response['message']['content']
        
        # 5. 使用されたURLの抽出ロジック
        used_urls = []
        for source_id, url in url_map.items():
            # 回答内に [1], [2], [3] などのIDが含まれているかチェック
            if f"[{source_id}]" in answer:
                used_urls.append(url)
                
        return QueryResponse(answer=answer, source_urls=used_urls)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# サーバー起動用のコード
if __name__ == "__main__":
    
    import uvicorn
    import os
    
    # 1. Start ngrok tunnel
    try:
        # This will use your default ngrok.yml config and authtoken
        public_url = ngrok.connect(8000).public_url
        print(f"\n🚀 Ngrok Tunnel is LIVE: {public_url}")
        print(f"🔗 Access your frontend at: {public_url}/")
        print(f"📡 API Endpoint is: {public_url}/ask")
        
        # 2. Update .env file so your frontend or other scripts can find it
        # This creates the file if it doesn't exist
        env_path = ".env"
        if not os.path.exists(env_path):
            with open(env_path, "w") as f:
                f.write("")
        
        set_key(env_path, "NGROK_URL", public_url)
        print(f"✅ URL saved to {env_path}\n")
        
    except Exception as e:
        print(f"❌ Failed to start ngrok: {e}")


    uvicorn.run(app, host="127.0.0.1", port=8000)
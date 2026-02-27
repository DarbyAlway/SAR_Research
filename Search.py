from elasticsearch import Elasticsearch, ConnectionError, AuthenticationException

# Initialize ES
es = Elasticsearch(
    "https://localhost:9200",
    basic_auth=("elastic", 'Q97p=u5NByYHFQ5X9iWO'),
    verify_certs=False,
    ssl_show_warn=False
)

def run_search():
    index_name = "mu" # Your index name
    search_query = "nnnnnasdwdas"
    
    try:
        print(f"Searching for '{search_query}' in title and content...")
        
        # Use multi_match to search across multiple fields
        response = es.search(
            index=index_name, 
            query={
                "multi_match": {
                    "query": search_query,
                    "fields": ["title^2", "content"] # title^2 makes title matches more important
                }
            }
        )

        results_found = response['hits']['total']['value']
        print(f"✅ Found {results_found} matches!\n")

        for hit in response['hits']['hits']:
            title = hit['_source'].get('title', 'No Title')
            url = hit['_source'].get('url', 'No URL')
            score = hit['_score']
            
            print(f"Score: {score:.2f} | Title: {title}")
            print(f"Link: {url}")
            print("-" * 30)

    except AuthenticationException:
        print("❌ Error: Invalid credentials.")
    except ConnectionError:
        print("❌ Error: Could not connect to Elasticsearch.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    run_search()
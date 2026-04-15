import streamlit as st
from google.cloud import discoveryengine
from google.api_core.client_options import ClientOptions # Lägg till denna import längst upp

# --- KONFIGURATION ---
PROJECT_ID = "aiar-api"
ENGINE_ID = "elit-ai_1776242274892" 

st.set_page_config(page_title="Elit AI Expert", page_icon="⚡")

st.title("⚡ Elit Instrument AI")
st.markdown("Ställ tekniska frågor om våra produkter direkt till våra produktblad.")

# Funktion för att anropa Google Cloud
def search_elit_knowledge(query):
    client_options = ClientOptions(api_endpoint="discoveryengine.googleapis.com")
    client = discoveryengine.SearchServiceClient(client_options=client_options)

    serving_config = f"projects/{PROJECT_ID}/locations/global/collections/default_collection/engines/{ENGINE_ID}/servingConfigs/default_search"

    # 1. Konfigurera SummarySpec med de 'hemliga' flaggorna
    summary_spec = discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec(
        summary_result_count=5,
        use_semantic_chunks=True,   # Tvingar LLM:en att läsa dina Layout-bitar
        include_citations=True,
        model_spec=discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec.ModelSpec(
            version="stable",
        ),
        model_prompt_spec=discoveryengine.SearchRequest.ContentSearchSpec.SummarySpec.ModelPromptSpec(
            preamble="Du är Elit Instruments tekniska expert. Extrahera tekniska data som vikt (kg) och mått extremt noga ur tabellerna."
        ),
    )

    # 2. HÄR ÄR NYCKELN: Byt från Document-mode till Chunk-mode
    content_search_spec = discoveryengine.SearchRequest.ContentSearchSpec(
        search_result_mode=discoveryengine.SearchRequest.ContentSearchSpec.SearchResultMode.CHUNKS,
        summary_spec=summary_spec
    )

    request = discoveryengine.SearchRequest(
        serving_config=serving_config,
        query=query,
        page_size=5,
        content_search_spec=content_search_spec,
    )

    return client.search(request)

# --- UI LOGIK ---
query = st.text_input("Vad vill du veta om våra produkter?", placeholder="T.ex. Vad väger Digital manometer F2?")

if query:
    with st.spinner("Letar i produktbladen..."):
            response = search_elit_knowledge(query)
            
# Visa svaret från Gemini
            st.subheader("Svar:")
            st.write(response.summary.summary_text)

            with st.expander("Se källor och dokument"):
                unique_sources = {}
                BUCKET_NAME = "elit-bucket" # <--- ÄNDRA TILL NAMNET PÅ DIN BUCKET

                for result in response.results:
                    chunk = result.chunk
                    title = chunk.document_metadata.title or "Okänt dokument"
                    gcs_uri = chunk.document_metadata.uri 
                    
                    if title not in unique_sources:
                        if gcs_uri.startswith("gs://"):
                            # Vi tar bara filnamnet från gs://-länken
                            # Exempel: gs://elit-filer/mapp/F2.pdf -> F2.pdf
                            filename = gcs_uri.split("/")[-1]
                            
                            # Skapa den publika länken
                            public_url = f"https://storage.googleapis.com/{BUCKET_NAME}/{filename}"
                            unique_sources[title] = public_url
                        else:
                            unique_sources[title] = gcs_uri

                # Skriv ut källorna som klickbara länkar
                if unique_sources:
                    for title, link in unique_sources.items():
                        st.markdown(f"🔗 [{title}]({link})")
                else:
                    st.info("Inga källor hittades.")

st.sidebar.info("Denna AI använder Elit Instruments officiella produktblad som enda källa.")

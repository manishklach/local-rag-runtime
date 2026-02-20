import gradio as gr
from rag_engine import retrieve_context, ask_llm


def chat(query):

    context, sources = retrieve_context(query)
    answer = ask_llm(context, query)

    source_text = "\n".join(sources)

    return answer, source_text


ui = gr.Interface(
    fn=chat,
    inputs=gr.Textbox(
        lines=3,
        placeholder="Ask about your documents..."
    ),
    outputs=[
        gr.Textbox(label="Answer"),
        gr.Textbox(label="Sources")
    ],
    title="Local RAG Runtime",
    description="Private AI assistant grounded on your local documents."
)

ui.launch()
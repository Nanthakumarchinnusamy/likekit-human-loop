from dotenv import load_dotenv
load_dotenv()  # This must be at the top to load your API keys

import asyncio
from livekit.agents import JobContext, WorkerOptions,  llm
from livekit.plugins  import speech_to_text, text_to_speech
import os
import logging

# Import our database functions
from . import database
from . import config

# Simple Knowledge Base for the Salon
# This is what the AI "knows"
KNOWLEDGE_BASE = {
    "what are your hours": "We are open from 9 AM to 6 PM, Tuesday through Saturday.",
    "what is your location": "We are located at 123 Main Street.",
    "do you offer haircuts": "Yes, we offer a full range of haircut and styling services.",
}

# This prompt tells the AI how to behave
PROMPT = """
You are a helpful and friendly AI receptionist for a salon.
Your goal is to answer the user's questions based *only* on the knowledge provided.
If the user asks a question that is not in your knowledge, you MUST respond with the exact phrase: "I_DO_NOT_KNOW"
Do not apologize or say anything else. Just say "I_DO_NOT_KNOW".
"""

async def agent_entry(ctx: JobContext):
    """
    This is the main function for the AI agent.
    It runs when a new call is received.
    """
    logging.info("Agent job started, connecting to services...")
    
    # 1. Setup STT and TTS plugins
    # Use Deepgram for Speech-to-Text
    stt = speech_to_text.Deepgram(api_key=os.environ.get("DEEPGRAM_API_KEY"))
    
    # Use Google for Text-to-Speech
    tts = text_to_speech.Google()

    # 2. Create the LLM (AI Brain)
    # We use OpenAI's GPT-4o-mini
    chat = llm.Chat(
        model=llm.ChatModels.GPT_4O_MINI,
        system_prompt=PROMPT,
    )
    
    # 3. Start the STT and TTS streams
    stt_stream = stt.stream()
    tts_stream = tts.stream()
    
    # Pipe audio from the user to the STT stream
    async for rtc_audio_frame in ctx.room.local_participant.audio:
        stt_stream.push_frame(rtc_audio_frame)

    # Greet the user
    logging.info("Greeting the user.")
    await tts_stream.say("Hi, welcome to the salon. How can I help you today?")
    await tts_stream.flush()

    # Main agent loop
    async for stt_result in stt_stream:
        if not stt_result.is_final:
            continue

        text = stt_result.alternatives[0].text
        if len(text) == 0:
            continue
            
        logging.info(f"User said: {text}")

        # Check if the user's question is in our knowledge base
        user_question = text.lower()
        found_answer = None
        for known_question, answer in KNOWLEDGE_BASE.items():
            if known_question in user_question:
                found_answer = answer
                break
        
        # Add the knowledge to the AI's chat history
        chat_history = [llm.ChatMessage(
            role=llm.ChatRole.SYSTEM,
            content=f"Known Question: {known_question}, Answer: {found_answer}"
        )]

        # Get a response from the AI
        llm_stream = await chat.chat(
            chat_history,
            prompt=text
        )

        response_text = ""
        async for chunk in llm_stream:
            response_text += chunk.text
        
        logging.info(f"AI said: {response_text}")

        # --- This is the Human-in-the-Loop Logic ---
        if "I_DO_NOT_KNOW" in response_text:
            logging.warning("AI does not know the answer. Escalating to human.")
            
            # 1. Tell the user we'll get back to them
            await tts_stream.say("That's a great question. Let me check with my supervisor and get back to you.")
            await tts_stream.flush()
            
            # 2. Create a help request in our database
            # We'll use the participant's ID as the 'customer_id'
            customer_id = ctx.room.local_participant.identity
            database.create_help_request(customer_id=customer_id, question=text)
            
            # 3. End the call
            await asyncio.sleep(2) # Give the user time to hear the message
            break # Exit the loop and end the job
        else:
            # AI knows the answer, so say it
            await tts_stream.say(response_text)
            await tts_stream.flush()

    logging.info("Agent job finished")


# --- Worker Setup ---
# This part is needed to run the agent
async def run_agent():
    # We need a Deepgram API key for this to work
    if not os.environ.get("DEEPGRAM_API_KEY"):
        logging.error("🔴 DEEPGRAM_API_KEY is not set in .env file. Agent cannot start.")
        return
        
    if not os.environ.get("LIVEKIT_URL"):
        logging.error("🔴 LIVEKIT_URL is not set in .env file. Agent cannot start.")
        return

    logging.info("Starting agent worker...")
    worker = WorkerOptions(
        entrypoint=agent_entry,
        # Set API keys for LiveKit
        ws_url=f"wss://{os.environ.get('LIVEKIT_URL')}",
        api_key=config.LIVEKIT_API_KEY,
        api_secret=config.LIVEKIT_API_SECRET,
    )
    worker.run()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    asyncio.run(run_agent())
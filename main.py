
import openai

from config import (
    APP_NAME,
    APP_VERSION,
    CODENAME,
    DEVELOPER,
    validate_config
)

from providers.nvidia import NVIDIAProvider
from core.assistant import NexusAssistant


def show_banner():

    print("=" * 55)

    print(r"""
    _   _ _______  ___   _ ____
   | \ | | ____\ \/ / | | / ___|
   |  \| |  _|  \  /| | | \___ \
   | |\  | |___ /  \| |_| |___) |
   |_| \_|_____/_/\_\\___/|____/
    """)

    print(f"PROJECT {CODENAME.upper()}")
    print(f"Version: {APP_VERSION}")
    print(f"Developer: {DEVELOPER}")
    print("Intelligence: NVIDIA Nemotron")
    print("Status: Ready")
    print("=" * 55)

    print("\nWelcome back, Piyush.")
    print("Type /help for available commands.")


def main():

    try:
        validate_config()

        provider = NVIDIAProvider()
        nexus = NexusAssistant(provider)

    except Exception as error:

        print(f"Initialisation failed: {error}")
        return

    show_banner()

    while True:

        try:

            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            command = user_input.lower()

            if command == "/exit":

                print("\nNEXUS: Shutting down. Goodbye!")
                break

            elif command == "/clear":

                nexus.clear_history()
                print("NEXUS: Conversation cleared.")
                continue

            elif command == "/status":

                print(f"Application: {APP_NAME}")
                print(f"Version: {APP_VERSION}")
                print(f"Model: {provider.model}")
                print(
                    "Stored messages:",
                    len(nexus.get_history())
                )
                print("Internet: Not integrated")
                print("Persistent memory: Not integrated")
                print("Voice: Not integrated")
                continue

            elif command == "/help":

                print("\nAVAILABLE COMMANDS")
                print("/help   - Display commands")
                print("/clear  - Clear conversation")
                print("/status - Display system status")
                print("/exit   - Shut down NEXUS")
                continue

            print("\nNEXUS: ", end="", flush=True)

            for chunk in nexus.respond(user_input):

                print(chunk, end="", flush=True)

            print()

        except openai.AuthenticationError:

            print("\n[ERROR] Invalid API credentials.")

        except openai.RateLimitError:

            print("\n[ERROR] API rate limit reached.")

        except openai.APITimeoutError:

            print("\n[ERROR] Request timed out.")

        except openai.APIConnectionError:

            print("\n[ERROR] Network connection failed.")

        except openai.APIStatusError as error:

            print(f"\n[ERROR] API status: {error.status_code}")

        except (KeyboardInterrupt, EOFError):

            print("\nNEXUS: Session terminated.")
            break

        except Exception as error:

            print(f"\n[ERROR] {error}")


if __name__ == "__main__":
    main()

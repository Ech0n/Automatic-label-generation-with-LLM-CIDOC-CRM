from groq import Groq, APIConnectionError, RateLimitError
import time


class LLM:
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.next_allowed_request_time = 0

    def parse_wait_time_from_headers(self, headers) -> float:
        retry_after = headers.get("retry-after")
        if retry_after:
            try:
                return float(retry_after) + 1.0
            except ValueError:
                pass

        reset_tokens = headers.get("x-ratelimit-reset-tokens")
        if reset_tokens:
            try:
                return float(reset_tokens.replace("s", "")) + 1.0
            except ValueError:
                pass

        reset_requests = headers.get("x-ratelimit-reset-requests")
        if reset_requests:
            try:
                minutes = 0
                seconds = 0
                if "m" in reset_requests:
                    parts = reset_requests.split("m")
                    minutes = float(parts[0])
                    seconds = float(parts[1].replace("s", ""))
                else:
                    seconds = float(reset_requests.replace("s", ""))
                return (minutes * 60) + seconds + 1.0
            except ValueError:
                pass

        return 5.0

    def ask(self, model, system_prompt: str, user_prompt: str):
        # print(f"Inpput prompt {user_prompt}")
        while True:
            now = time.time()
            if now < self.next_allowed_request_time:
                sleep_duration = self.next_allowed_request_time - now
                print(
                    f"Rate Limit active. Sleeping for {sleep_duration:.2f} seconds..."
                )
                time.sleep(sleep_duration)

            try:
                completion = self.client.chat.completions.create(
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt,
                        },
                        {
                            "role": "user",
                            "content": user_prompt,
                        },
                    ],
                    model=model,
                    temperature=0.1,
                )
                # print(f"response {completion.choices[0].message.content}")
                return completion.choices[0].message.content

            except RateLimitError as e:
                print(f"429 Too Many Requests.")
                wait_time = self.parse_wait_time_from_headers(e.response.headers)
                self.next_allowed_request_time = time.time() + wait_time
                print(f"   Retrying in {wait_time:.2f}s")

            except APIConnectionError as e:
                print("The server could not be reached.")
                print(e.__cause__)
                time.sleep(5)

            except Exception as e:
                print(f"Unexpected Error: {e}")
                return None

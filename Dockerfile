FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    wget gnupg2 unzip curl \
    fonts-liberation libasound2 libatk-bridge2.0-0 libatk1.0-0 \
    libatspi2.0-0 libcups2 libdbus-1-3 libdrm2 libgbm1 libgtk-3-0 \
    libnspr4 libnss3 libwayland-client0 libxcomposite1 libxdamage1 \
    libxfixes3 libxkbcommon0 libxrandr2 libxshmfence1 xdg-utils \
    && rm -rf /var/lib/apt/lists/*

RUN wget -q -O /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
    && dpkg -i /tmp/chrome.deb || apt-get install -f -y \
    && rm -f /tmp/chrome.deb

# Get Chrome major version and download matching chromedriver
RUN CHROME_MAJOR=$(google-chrome --version | grep -oP '\d+' | head -1) \
    && CHROME_FULL=$(google-chrome --version | grep -oP '[\d.]+') \
    && echo "Chrome: ${CHROME_FULL}" \
    && DRIVER_URL=$(curl -s "https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json" \
       | python3 -c "import sys,json; data=json.load(sys.stdin); versions=[v for v in data['versions'] if v['version'].startswith('${CHROME_MAJOR}.')]; print(versions[-1]['downloads']['chromedriver']['linux64'] if versions else '')" 2>/dev/null) \
    && if [ -n "$DRIVER_URL" ]; then \
         echo "Downloading chromedriver from: $DRIVER_URL" \
         && wget -q -O /tmp/chromedriver.zip "$DRIVER_URL" \
         && unzip /tmp/chromedriver.zip -d /tmp/ \
         && mv /tmp/chromedriver-linux64/chromedriver /usr/local/bin/ \
         && chmod +x /usr/local/bin/chromedriver; \
       else \
         echo "Falling back to CfT endpoint" \
         && wget -q -O /tmp/chromedriver.zip "https://storage.googleapis.com/chrome-for-email-testing-public/${CHROME_FULL}/linux64/chromedriver-linux64.zip" \
         && unzip /tmp/chromedriver.zip -d /tmp/ \
         && mv /tmp/chromedriver-linux64/chromedriver /usr/local/bin/ 2>/dev/null \
         && chmod +x /usr/local/bin/chromedriver; \
       fi \
    && rm -rf /tmp/chromedriver* \
    && chromedriver --version

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 5000
CMD ["python", "app.py"]

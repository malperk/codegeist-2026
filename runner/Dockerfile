# One image for every place the runner executes (local, Cloud Run, Bitbucket Pipelines).
# JDK 8 builds old Apache Commons Lang and Closure Compiler commits; the harness runs inside it
# without Docker.
FROM eclipse-temurin:8-jdk

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-jwt python3-cryptography git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Full history of the projects under test, as published by Apache and Google.
RUN git clone --bare --quiet https://github.com/apache/commons-lang.git /opt/commons-lang.git
RUN git clone --bare --quiet https://github.com/google/closure-compiler.git /opt/closure-compiler.git

# Test-time libraries (JUnit 4.12, Hamcrest 1.3, EasyMock 3.2, Commons IO 2.4, JCIP, JSR-305).
COPY .cache/lib/ /opt/deps/
COPY harness/ /opt/app/harness/
COPY benchmark/ /opt/app/benchmark/
COPY runner/server.py /opt/app/runner/server.py

ENV RUNNER_MODE=local \
    RUNNER_LIB=/opt/deps \
    RUNNER_GIT=/opt/commons-lang.git \
    RUNNER_GIT_CLOSURE=/opt/closure-compiler.git \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /opt/app/harness
EXPOSE 8080
# Default: the HTTP service (Cloud Run). `docker run IMAGE python3 selfcheck.py` still works.
CMD ["python3", "/opt/app/runner/server.py"]

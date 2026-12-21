CXX = g++
CXXFLAGS = -std=c++20 -O3 -march=sapphirerapids -Wall -Wno-unused-variable -Wno-misleading-indentation
HDR = src/gguf.h src/kern.h src/engine.h
all: build/ember
build/ember: src/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $< -lpthread
build/test_kern: src/test_kern.cpp src/gguf.h src/kern.h
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $< -lpthread
test: build/test_kern
	build/test_kern

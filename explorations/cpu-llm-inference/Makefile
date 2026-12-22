CXX = g++
CXXFLAGS = -std=c++20 -O3 -march=sapphirerapids -Wall -Wno-unused-variable -Wno-misleading-indentation -Wno-ignored-attributes
ifdef PROFILE
CXXFLAGS += -DPROFILE
endif
HDR = src/arch.h src/gguf.h src/kern.h src/engine.h
all: build/ember build/ember-qwen3
build/ember: src/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $< -lpthread
build/ember-qwen3: src/main.cpp $(HDR)
	mkdir -p build && $(CXX) $(CXXFLAGS) -DQWEN3 -o $@ $< -lpthread
build/test_kern: src/test_kern.cpp src/arch.h src/gguf.h src/kern.h
	mkdir -p build && $(CXX) $(CXXFLAGS) -o $@ $< -lpthread
test: build/test_kern
	build/test_kern
build/quantize.so: src/quantize.cpp
	mkdir -p build && $(CXX) -std=c++20 -O3 -march=sapphirerapids -ffast-math -fopenmp -shared -fPIC -o $@ $<

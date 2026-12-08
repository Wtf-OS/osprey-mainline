from pathlib import Path

p = Path.home() / 'osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'
text = p.read_text()
changes = [
    ('\tvoid clear();', '\tvoid clear(PipelineHandler *pipe);'),
    ('void SimpleFrames::clear()\n{\n\tframeInfo_.clear();\n}', '''void SimpleFrames::clear(PipelineHandler *pipe)
{
    // Completed buffers can still be waiting for IPA metadata when the ISP stops.
    while (!frameInfo_.empty()) {
        Request *request = frameInfo_.begin()->second.request;
        frameInfo_.erase(frameInfo_.begin());
        pipe->cancelRequest(request);
    }
}'''),
    ('\t\tpipe()->cancelRequest(conversionQueue_.front().request);\n\t\tconversionQueue_.pop();\n\t}\n}',
     '\t\tconversionQueue_.pop();\n\t}\n\tframeInfo_.clear(pipe());\n}'),
    ('\tdata->frameInfo_.clear();\n\tdata->clearIncompleteRequests();', '\tdata->clearIncompleteRequests();'),
]
for old, new in changes:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
p.write_text(text)
print('Cancel every unfinished frame when stopping the simple pipeline')

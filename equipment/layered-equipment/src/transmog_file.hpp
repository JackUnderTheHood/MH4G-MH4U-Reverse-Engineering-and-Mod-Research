#pragma once
#include <CTRPluginFramework.hpp>

// The only SD boundary. Keep the original save archive and QoL preferences separate.
// Result 1 is a complete transfer, 0 means an absent file, -1 is an I/O failure.
extern "C" __attribute__((noinline)) int TransmogFile(unsigned slot, unsigned bank,
                                                       void* bytes, unsigned size, bool write) {
    using CTRPluginFramework::File;
    constexpr const char* paths[] = {
        "/luma/plugins/000400000011D700/MH4G-transmog-1.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-2.bin",
        "/luma/plugins/000400000011D700/MH4G-transmog-3.bin",
    };
    if (slot >= 3 || bank > 1 || !size) return -1;
    File file;
    if (!write && File::Exists(paths[slot]) == 0) return 0;
    if (File::Open(file, paths[slot], write ? File::RWC | File::SYNC : File::READ) != File::SUCCESS)
        return -1;
    const unsigned offset = bank * size;
    const bool complete = file.Seek(offset, File::SET) == File::SUCCESS &&
        (write ? file.Write(bytes, size) : file.Read(bytes, size)) == File::SUCCESS &&
        file.Tell() == offset + size;
    return file.Close() == File::SUCCESS && complete ? 1 : -1;
}

// Test host: runs one kernel of an Ore SPIR-V module through Vulkan. Not part of Ore itself.
// vk_run MODULE KERNEL ITEMS [ARG...]   ARG: i:INT  f:FLOAT  s:FILE:ELEMSIZE (slice; rewritten in place)
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <vulkan/vulkan.h>
#define CK(x) do { VkResult r_ = (x); if (r_) { fprintf(stderr, "%s: Vulkan error %d\n", #x, r_); exit(1); } } while (0)
static VkDevice dev; static VkPhysicalDevice pd;
typedef struct { VkBuffer b; VkDeviceMemory m; void *p; uint64_t addr, size; const char *file; } Buf;
static Buf mk(uint64_t n) {
  Buf b = { .size = n };
  CK(vkCreateBuffer(dev, &(VkBufferCreateInfo){ .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = n, .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT | VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT }, 0, &b.b));
  VkMemoryRequirements q; vkGetBufferMemoryRequirements(dev, b.b, &q);
  VkPhysicalDeviceMemoryProperties mp; vkGetPhysicalDeviceMemoryProperties(pd, &mp);
  uint32_t t = 0, f = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
  while (!((q.memoryTypeBits >> t) & 1) || (mp.memoryTypes[t].propertyFlags & f) != f) t++;
  VkMemoryAllocateFlagsInfo fl = { .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO, .flags = VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT };
  CK(vkAllocateMemory(dev, &(VkMemoryAllocateInfo){ .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, .pNext = &fl, .allocationSize = q.size, .memoryTypeIndex = t }, 0, &b.m));
  CK(vkBindBufferMemory(dev, b.b, b.m, 0)); CK(vkMapMemory(dev, b.m, 0, VK_WHOLE_SIZE, 0, &b.p));
  b.addr = vkGetBufferDeviceAddress(dev, &(VkBufferDeviceAddressInfo){ .sType = VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO, .buffer = b.b });
  return b;
}
int main(int c, char **v) {
  if (c < 4) return fprintf(stderr, "usage: vk_run MODULE KERNEL ITEMS [ARG...]\n"), 2;
  FILE *f = fopen(v[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f); uint32_t *code = malloc(n); if (fread(code, 1, n, f) != (size_t)n) return 1; fclose(f);
  VkInstance in; CK(vkCreateInstance(&(VkInstanceCreateInfo){ .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &(VkApplicationInfo){ .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_2 } }, 0, &in));
  uint32_t one = 1; VkResult er = vkEnumeratePhysicalDevices(in, &one, &pd); if (er < 0 || !one) return puts("no Vulkan device"), 1;
  VkPhysicalDeviceProperties pr; vkGetPhysicalDeviceProperties(pd, &pr); fprintf(stderr, "device: %s\n", pr.deviceName);
  VkPhysicalDeviceVulkan12Features f12 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .bufferDeviceAddress = 1, .shaderInt8 = 1, .storageBuffer8BitAccess = 1 };
  float prio = 1; uint32_t fam = 0;
  CK(vkCreateDevice(pd, &(VkDeviceCreateInfo){ .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .pNext = &f12, .queueCreateInfoCount = 1,
    .pQueueCreateInfos = &(VkDeviceQueueCreateInfo){ .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = fam, .queueCount = 1, .pQueuePriorities = &prio },
    .pEnabledFeatures = &(VkPhysicalDeviceFeatures){ .shaderInt64 = 1 } }, 0, &dev));
  VkQueue q; vkGetDeviceQueue(dev, fam, 0, &q);
  uint64_t pc[16] = {0}, items = strtoull(v[3], 0, 10); int k = 3, nb = 0; Buf bufs[16], trap = mk(4); *(uint32_t *)trap.p = 0;
  pc[0] = trap.addr; pc[1] = 0; pc[2] = items;
  for (int i = 4; i < c; i++) {
    if (v[i][0] == 'i') pc[k++] = strtoll(v[i] + 2, 0, 10);
    else if (v[i][0] == 'f') { float x = strtof(v[i] + 2, 0); memcpy(&pc[k++], &x, 4); }
    else { char *e = strrchr(v[i], ':'); int es = atoi(e + 1); *e = 0; FILE *g = fopen(v[i] + 2, "rb"); fseek(g, 0, SEEK_END); long z = ftell(g); rewind(g);
      Buf b = mk(z); b.file = v[i] + 2; if (fread(b.p, 1, z, g) != (size_t)z) return 1; fclose(g); pc[k++] = b.addr; pc[k++] = z / es; bufs[nb++] = b; }
  }
  VkShaderModule sm; CK(vkCreateShaderModule(dev, &(VkShaderModuleCreateInfo){ .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = n, .pCode = code }, 0, &sm));
  VkPipelineLayout pl; CK(vkCreatePipelineLayout(dev, &(VkPipelineLayoutCreateInfo){ .sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .pushConstantRangeCount = 1, .pPushConstantRanges = &(VkPushConstantRange){ VK_SHADER_STAGE_COMPUTE_BIT, 0, 128 } }, 0, &pl));
  VkPipeline p; CK(vkCreateComputePipelines(dev, 0, 1, &(VkComputePipelineCreateInfo){ .sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO, .layout = pl, .stage = { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_COMPUTE_BIT, .module = sm, .pName = v[2] } }, 0, &p));
  VkCommandPool cp; CK(vkCreateCommandPool(dev, &(VkCommandPoolCreateInfo){ .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .queueFamilyIndex = fam }, 0, &cp));
  VkCommandBuffer cb; CK(vkAllocateCommandBuffers(dev, &(VkCommandBufferAllocateInfo){ .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = cp, .commandBufferCount = 1 }, &cb));
  CK(vkBeginCommandBuffer(cb, &(VkCommandBufferBeginInfo){ .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO }));
  vkCmdBindPipeline(cb, VK_PIPELINE_BIND_POINT_COMPUTE, p); vkCmdPushConstants(cb, pl, VK_SHADER_STAGE_COMPUTE_BIT, 0, 128, pc);
  vkCmdDispatch(cb, (items + 63) / 64, 1, 1); CK(vkEndCommandBuffer(cb));
  struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a);
  CK(vkQueueSubmit(q, 1, &(VkSubmitInfo){ .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &cb }, 0)); CK(vkQueueWaitIdle(q));
  clock_gettime(CLOCK_MONOTONIC, &b); fprintf(stderr, "%.3f ms\n", (b.tv_sec - a.tv_sec)*1e3 + (b.tv_nsec - a.tv_nsec)*1e-6);
  uint32_t t = *(uint32_t *)trap.p; if (t) { static const char *w[] = { "?", "index out of bounds", "division by zero", "assertion failed", "requires clause violated", "ensures clause violated" }; printf("trap: %s line %u\n", w[t >> 24], t & 0xffffff); return 134; }
  for (int i = 0; i < nb; i++) { FILE *g = fopen(bufs[i].file, "wb"); fwrite(bufs[i].p, 1, bufs[i].size, g); fclose(g); }
}

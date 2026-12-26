from typing import List

class HIPCodeGenerator:
    """
    مترجم خلفي (Backend CodeGen) لتوليد كود AMD HIP C++ 
    متوافق مع معمارية مسرعات AMD من تمثيل الـ IR.
    """
    def __init__(self, kernel_name: str):
        self.kernel_name = kernel_name

    def generate_code(self) -> str:
        hip_code = f"""
#include <hip/hip_runtime.h>
#include <stdio.h>

__global__ void {self.kernel_name}_hip_kernel(const float* input, float* output, int n) {{
    int idx = hipBlockDim_x * hipBlockIdx_x + hipThreadIdx_x;
    if (idx < n) {{
        // تنفيذ عملية الحوسبة المتوازية على معالجات AMD ROCm
        output[idx] = input[idx] * 2.0f;
    }}
}}

extern "C" void launch_{self.kernel_name}_hip(const float* d_in, float* d_out, int n) {{
    hipLaunchKernelGGL({self.kernel_name}_hip_kernel, dim3(256), dim3(256), 0, 0, d_in, d_out, n);
}}
        """
        return hip_code.strip()

if __name__ == "__main__":
    generator = HIPCodeGenerator("agent_vector_scale")
    print(generator.generate_code())

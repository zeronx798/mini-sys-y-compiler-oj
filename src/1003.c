// test_03_const_math.c
int main() {
    const int magic = 100;
    int x = 50;
    // 测试常量和变量混合运算，以及减法
    int y = magic - x;
    int z = magic + 5;
    printf("%d, %d", y, z);
    return 0;
}
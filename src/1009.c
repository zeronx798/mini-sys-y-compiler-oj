const int GLOBAL_CONST = 100;
int global_var = 10;

int main() {
    int x = 666;
    int y = -20;

    // 1. 测试作用域遮蔽 (Shadowing)
    {
        int x = 1; // 遮蔽外部 x
        int z = 2;
        printf("Inner Scope 1: x=%d, z=%d\n", x, z);

        {
            int x = 3; // 再次遮蔽
            int w = 4;
            printf("Inner Scope 2: x=%d, w=%d\n", x, w);

            // 2. 测试一元运算符堆叠
            // !-20 -> !非0 -> 0
            // - - 5 -> 5
            // 结果 = 3 + 0 + 5 = 8
            int res = x + !y + 5;
            printf("Unary Calc: %d\n", res);
        }

        // 回到 Scope 1，x 应该是 1
        // z 是 2
        // GLOBAL_CONST 是 100
        // 结果 = 1 + 2 + 100 = 103
        int recover = x + z + GLOBAL_CONST;
        printf("Scope Recover: %d\n", recover);
    }

    // 回到 Main，x 应该是 666
    printf("Outer Scope: x=%d\n", x);

    // 3. 终极算术优先级测试
    // 表达式：666 + 10 * (100 - 90) - (-20) / 4 + 10 % 3
    // = 666 + 10 * 10 - (-5) + 1
    // = 666 + 100 + 5 + 1
    // = 772
    int math = x + global_var * (GLOBAL_CONST - 90) - y / 4 + global_var % 3;
    printf("Math Magic: %d\n", math);

    // 4. 读写混合交互
    printf("Please input 888:\n");
    int input;
    input = getint();

    // 5. 逻辑非与其他运算混合
    // 如果输入 888
    // !888 = 0
    // 0 + 10 = 10
    int logic = !input + global_var;
    printf("Logic Check: %d\n", logic);

    return 0;
}

/*
Inner Scope 1: x=1, z=2
Inner Scope 2: x=3, w=4
Unary Calc: 8
Scope Recover: 103
Outer Scope: x=666
Math Magic: 772
Please input 888:
Logic Check: 10
*/

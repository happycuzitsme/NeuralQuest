import sys
import json
import traceback

def run_validation():
    try:
        # 1. Read JSON input payload from stdin
        input_data = sys.stdin.read().strip()
        if not input_data:
            print(json.dumps({
                "status": "error",
                "passed": False,
                "error": "No input payload received from stdin."
            }))
            return
            
        try:
            data = json.loads(input_data)
        except json.JSONDecodeError as e:
            print(json.dumps({
                "status": "error",
                "passed": False,
                "error": f"Invalid JSON payload: {str(e)}"
            }))
            return
            
        code = data.get("code", "")
        test_cases = data.get("test_cases", [])
        
        # 2. Syntax Check compilation
        try:
            compiled_code = compile(code, "<student_code>", "exec")
        except SyntaxError as e:
            tb = traceback.format_exception_only(type(e), e)
            print(json.dumps({
                "status": "error",
                "passed": False,
                "error": "Syntax Error:\n" + "".join(tb).strip(),
                "results": []
            }))
            return

        # 3. Setup isolated scopes for execution
        # Note: The docker container isolation is our primary security layer.
        local_scope = {}
        global_scope = {
            "__builtins__": __builtins__
        }
        
        try:
            exec(compiled_code, global_scope, local_scope)
        except Exception as e:
            tb = traceback.format_exc()
            print(json.dumps({
                "status": "error",
                "passed": False,
                "error": f"Runtime Error during module initialization:\n{tb}",
                "results": []
            }))
            return
            
        # 4. Find the entry point function 'solution'
        target_name = "solution"
        func = local_scope.get(target_name) or global_scope.get(target_name)
        
        if not func or not callable(func):
            print(json.dumps({
                "status": "error",
                "passed": False,
                "error": f"Validation failed: Function '{target_name}' must be defined and callable.",
                "results": []
            }))
            return

        # 5. Run test cases
        results = []
        all_passed = True
        
        for idx, tc in enumerate(test_cases):
            inputs = tc.get("inputs", [])
            expected = tc.get("expected")
            
            # Ensure inputs is a list
            if not isinstance(inputs, list):
                inputs = [inputs]
                
            try:
                output = func(*inputs)
                passed = (output == expected)
                if not passed:
                    all_passed = False
                    
                results.append({
                    "test_case": idx,
                    "inputs": inputs,
                    "expected": expected,
                    "output": output,
                    "passed": passed,
                    "error": None
                })
            except Exception as e:
                all_passed = False
                tb = traceback.format_exception_only(type(e), e)
                results.append({
                    "test_case": idx,
                    "inputs": inputs,
                    "expected": expected,
                    "output": None,
                    "passed": False,
                    "error": "".join(tb).strip()
                })
                
        # 6. Report results
        print(json.dumps({
            "status": "success",
            "passed": all_passed,
            "results": results
        }))

    except Exception as e:
        print(json.dumps({
            "status": "error",
            "passed": False,
            "error": f"Validator framework failure: {str(e)}"
        }))

if __name__ == "__main__":
    run_validation()
